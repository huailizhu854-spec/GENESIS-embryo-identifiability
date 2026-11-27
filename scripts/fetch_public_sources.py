#!/usr/bin/env python3
"""Restore exact source bytes from official PMC/Europe PMC services.

No publisher originals are shipped in public_repo_staging. This acquisition step
is separate from offline reproduction. Existing correct objects are reused;
wrong bytes never overwrite a content-addressed expected object.
"""
from __future__ import annotations
import argparse
import csv
from datetime import datetime, timezone
import hashlib
import io
import json
from pathlib import Path, PurePosixPath
import re
import time
from urllib.parse import parse_qs, urlsplit, unquote
import urllib.request
import zipfile

OFFICIAL_HOSTS={'pmc-oa-opendata.s3.amazonaws.com','www.ebi.ac.uk','www.ncbi.nlm.nih.gov','pmc.ncbi.nlm.nih.gov','ftp.ncbi.nlm.nih.gov'}
METADATA='https://pmc-oa-opendata.s3.amazonaws.com/metadata/{pmcid}.{version}.json'


def safe_path(root, relative):
    p=PurePosixPath(relative)
    if not relative or p.is_absolute() or '..' in p.parts or '\\' in relative:
        raise ValueError('Unsafe relative source path')
    dest=root.joinpath(*p.parts)
    if dest.is_symlink() or not dest.resolve().is_relative_to(root.resolve()):
        raise ValueError('Unsafe source destination')
    return dest


def expected_objects(root):
    frozen=json.loads((root/'provenance/frozen_source_objects.json').read_text())
    with (root/'supplemental_fetch_manifest.csv').open(newline='') as f:supp=list(csv.DictReader(f))
    metadata={}
    for path in sorted((root/'audits').glob('*.audit.json')):
        audit=json.loads(path.read_text());pmcid=audit['metadata'].get('pmcid')
        for source in audit['metadata']['source_files']:
            metadata.setdefault(source['path'],{'pmcid':pmcid,'original_filename':source.get('original_filename'),'pmc_version':source.get('pmc_version',1)})
    objects={}
    for row in frozen+supp:
        relative=row.get('relative_path') or row['path'];source={**metadata.get(relative,{}),**row}
        rec={'path':relative,'sha256':source['sha256'],'bytes':int(source['bytes']),'pmcid':source.get('pmcid'),
             'original_filename':source.get('original_filename'),'pmc_version':int(source.get('pmc_version',1)),
             'observed_url':source.get('url'),'origin':'frozen_v2' if 'relative_path' not in row else 'separately_fetched'}
        if not re.fullmatch(r'[0-9a-f]{64}',rec['sha256']):raise ValueError('Invalid expected hash')
        if relative in objects and (objects[relative]['sha256'],objects[relative]['bytes'])!=(rec['sha256'],rec['bytes']):
            raise ValueError('Conflicting immutable manifests')
        safe_path(root,relative);objects[relative]=rec
    return [objects[k] for k in sorted(objects)]


def verify_bytes(raw, item):
    return len(raw)==item['bytes'] and hashlib.sha256(raw).hexdigest()==item['sha256']


def official_url(url):
    if url.startswith('s3://pmc-oa-opendata/'):
        url='https://pmc-oa-opendata.s3.amazonaws.com/'+url[len('s3://pmc-oa-opendata/'):]
    parts=urlsplit(url)
    if parts.scheme!='https' or parts.hostname not in OFFICIAL_HOSTS or parts.username or parts.password:
        raise ValueError('Only explicit official HTTPS source endpoints are permitted')
    return url


def matching_zip_members(raw, item, depth=0):
    """Read members without extractall; an inner SHA-256 is always mandatory."""
    if depth>2 or not zipfile.is_zipfile(io.BytesIO(raw)):return []
    matches=[]
    with zipfile.ZipFile(io.BytesIO(raw)) as archive:
        for info in sorted(archive.infolist(),key=lambda x:x.filename):
            p=PurePosixPath(info.filename)
            if info.is_dir() or p.is_absolute() or '..' in p.parts or '\\' in info.filename:continue
            if info.file_size>512*1024*1024:continue
            if info.file_size==item['bytes'] and (not item.get('original_filename') or p.name==item['original_filename']):
                candidate=archive.read(info)
                if verify_bytes(candidate,item):matches.append((info.filename,candidate))
            elif p.suffix.lower()=='.zip':
                for name,candidate in matching_zip_members(archive.read(info),item,depth+1):
                    matches.append((info.filename+'!'+name,candidate))
    return matches


class OfficialRedirectHandler(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, request, fp, code, msg, headers, newurl):
        official_url(newurl)
        return super().redirect_request(request, fp, code, msg, headers, newurl)


class OfficialClient:
    def __init__(self, interval=0.5, timeout=60):
        self.interval,self.timeout,self.last=interval,timeout,0.0
        self.responses={};self.metadata_cache={}
        self.opener=urllib.request.build_opener(OfficialRedirectHandler())
    def get(self,url):
        url=official_url(url)
        if url in self.responses:return self.responses[url]
        delay=self.interval-(time.monotonic()-self.last)
        if delay>0:time.sleep(delay)
        request=urllib.request.Request(url,headers={'User-Agent':'GENESIS-exact-source-restoration/0.3'})
        self.last=time.monotonic()
        with self.opener.open(request,timeout=self.timeout) as response:
            official_url(response.geturl());status=response.status;raw=response.read()
        if status!=200 or not raw:raise ValueError('Official endpoint did not return nonempty HTTP 200 content')
        md5=parse_qs(urlsplit(url).query).get('md5',[None])[0]
        if md5 and hashlib.md5(raw).hexdigest()!=md5:raise ValueError('Official MD5 mismatch')
        result=(raw,{'url':url,'http_status':status,'download_bytes':len(raw),'download_sha256':hashlib.sha256(raw).hexdigest(),'official_md5':md5,'official_md5_verified':bool(md5)})
        self.responses[url]=result;return result
    def metadata(self,item):
        pmcid=item.get('pmcid')
        if not pmcid or not re.fullmatch(r'PMC\d+',pmcid):raise ValueError('No valid PMCID for official discovery')
        key=(pmcid,item['pmc_version'])
        if key not in self.metadata_cache:
            raw,record=self.get(METADATA.format(pmcid=pmcid,version=item['pmc_version']))
            value=json.loads(raw)
            if value.get('pmcid')!=pmcid:raise ValueError('Official metadata identity mismatch')
            self.metadata_cache[key]=(value,record)
        return self.metadata_cache[key]


def acquire_one(root,item,client):
    target=safe_path(root,item['path'])
    if target.exists():
        if not verify_bytes(target.read_bytes(),item):raise ValueError('Existing source fails its immutable SHA-256/size; no overwrite performed: '+item['path'])
        return {'path':item['path'],'status':'verified_existing','sha256':item['sha256'],'bytes':item['bytes']}
    candidates=[];attempts=[];metadata=None
    try:
        metadata,_=client.metadata(item)
        names=[metadata.get('xml_url'),metadata.get('pdf_url'),*metadata.get('media_urls',[])]
        suffix=Path(item['path']).suffix
        for rawurl in names:
            if not rawurl:continue
            url=official_url(rawurl);basename=Path(unquote(urlsplit(url).path)).name
            if (item.get('original_filename') and basename==item['original_filename']) or (suffix=='.xml' and rawurl==metadata.get('xml_url')):
                candidates.append((url,'official_metadata_exact_name'))
        if item.get('observed_url'):
            observed=official_url(item['observed_url'])
            if not any(urlsplit(url).path==urlsplit(observed).path for url,_ in candidates):candidates.append((observed,'recorded_original_url'))
        for rawurl in names:
            if not rawurl:continue
            url=official_url(rawurl);ext=Path(urlsplit(url).path).suffix.lower()
            if ext=='.zip' or (not item.get('original_filename') and ext==suffix):candidates.append((url,'official_metadata_container_or_hash_search'))
    except Exception as error:
        attempts.append({'stage':'metadata','error':str(error)})
        if item.get('observed_url'):candidates.append((official_url(item['observed_url']),'recorded_original_url'))
    if item['path'].endswith('.xml') and item.get('pmcid'):
        candidates.append((f"https://www.ebi.ac.uk/europepmc/webservices/rest/{item['pmcid']}/fullTextXML",'official_europe_pmc_fallback'))
    seen=set()
    for url,discovery in candidates:
        if url in seen:continue
        seen.add(url)
        try:
            raw,receipt=client.get(url);member=None;payload=None
            if verify_bytes(raw,item):payload=raw
            else:
                found=matching_zip_members(raw,item)
                if len(found)==1:member,payload=found[0]
                elif len(found)>1 and len({x[1] for x in found})==1:member,payload=found[0]
            if payload is None:
                attempts.append({**receipt,'discovery':discovery,'status':'does_not_match_frozen_expected_bytes'});continue
            target.parent.mkdir(parents=True,exist_ok=True);part=target.with_name(target.name+'.part')
            try:
                part.write_bytes(payload)
                if not verify_bytes(part.read_bytes(),item):raise ValueError('Post-write source verification failed')
                part.replace(target)
            finally:
                if part.exists():part.unlink()
            return {**receipt,'path':item['path'],'status':'restored_exact','sha256':item['sha256'],'bytes':len(payload),
                    'archive_member':member,'discovery':discovery,'attempts':attempts,'metadata_license_code':metadata.get('license_code') if metadata else None}
        except Exception as error:attempts.append({'url':url,'discovery':discovery,'error':str(error)})
    return {'path':item['path'],'status':'failed_exact_bytes_unavailable','expected_sha256':item['sha256'],'attempts':attempts}


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--root',type=Path,default=Path(__file__).resolve().parents[1])
    ap.add_argument('--plan',action='store_true',help='Print expected object identities without network calls or writes')
    ap.add_argument('--verify-only',action='store_true',help='Check local SHA-256/size without network calls or writes')
    ap.add_argument('--only-pmcid',action='append',help='Optional bounded recovery subset')
    ap.add_argument('--interval',type=float,default=0.5,help='Minimum seconds between official requests')
    ap.add_argument('--timeout',type=int,default=60)
    args=ap.parse_args();root=args.root.resolve();items=expected_objects(root)
    if args.only_pmcid:items=[x for x in items if x.get('pmcid') in args.only_pmcid]
    if args.plan:print(json.dumps({'objects':items,'network_calls':0,'writes':0},indent=2));return 0
    if args.verify_only:
        failed=[x['path'] for x in items if not safe_path(root,x['path']).is_file() or not verify_bytes(safe_path(root,x['path']).read_bytes(),x)]
        print(json.dumps({'objects_checked':len(items),'failed':failed,'all_passed':not failed},indent=2));return int(bool(failed))
    if args.interval<0 or args.timeout<=0:ap.error('Interval must be nonnegative and timeout positive')
    client=OfficialClient(args.interval,args.timeout);log=root/'local_retrieval/source_fetch_log.jsonl';log.parent.mkdir(parents=True,exist_ok=True)
    for item in items:
        try:record=acquire_one(root,item,client)
        except Exception as error:record={'path':item['path'],'status':'failed','error':str(error)}
        record['checked_at_utc']=datetime.now(timezone.utc).isoformat()
        with log.open('a',encoding='utf-8') as f:f.write(json.dumps(record,ensure_ascii=False)+'\n')
        print(json.dumps(record,ensure_ascii=False),flush=True)
        if record['status'].startswith('failed'):return 1
    return 0

if __name__=='__main__':raise SystemExit(main())
