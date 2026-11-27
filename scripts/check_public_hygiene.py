"""Inspect staged content and Office/PDF internals. Run before adding recovered sources."""
import argparse
import csv
import hashlib
import html
import io
import json
from pathlib import Path
import re
from urllib.parse import unquote
from zipfile import ZipFile

import pymupdf
from PIL import Image

SOURCE_DIRS={'downloads_full','downloads_run','supplemental_fetched_objects','local_retrieval','round3_paper_records'}
CACHE_DIRS={'__pycache__','.pytest_cache','.mypy_cache','.ruff_cache','.cache','.work','.venv','node_modules','tmp','temp'}
CACHE_FILES={'.DS_Store','Thumbs.db','desktop.ini'}
CACHE_END=('.pyc','.pyo','.part','.tmp','.temp','.swp','.bak','~')
S2='S2_Text_QuickStart_and_Reporting_Templates'
QUICK='templates/QUICKSTART_FOR_EMBRYO_RESEARCHERS'
MAIN='GENESIS_Manuscript_Round7_Patched'
DOCUMENTS={f'{s}.{ext}' for s in (MAIN,S2,QUICK) for ext in ('docx','pdf')}|{'S1_Text.pdf'}
DOCUMENTS.update(f'Figures/Fig{i}.pdf' for i in range(1,6))
BOOK='templates/GENESIS_Embryo_Reporting_Templates_Blank.xlsx'
PRIVATE_PREFIXES=('mnt','Users','home','root','workspace','private/var','private/tmp','tmp')
ABSOLUTE=re.compile(r'(?i)(?<![\w.])(?:[a-z]:/(?!/)|/(?:'+
                    '|'.join(PRIVATE_PREFIXES)+r')/(?=[\w.~-])|file:/{2,}(?=[a-z/]))')
PLACEHOLDERS=('PENDING_'+'GITHUB','PENDING_'+'ZENODO')
TEXT_TYPES={'.py','.md','.json','.csv','.log','.txt','.cff','.xml','.svg','.toml','.yaml','.yml','.lock','.xcu','.rels','.mjs','.sh'}
OFFICE={'.docx','.xlsx','.pptx'}

def digest(p):
    with p.open('rb') as f:
        return hashlib.file_digest(f,'sha256').hexdigest()

def bad_cache(p):
    return any(n in CACHE_DIRS for n in p.parts) or p.name in CACHE_FILES or p.name.lower().endswith(CACHE_END) or p.name.startswith(('~$','.#'))

def text_flags(s, *, binary=False):
    s=html.unescape(unquote(s)).replace('\\\\','/').replace('\\','/')
    expression=BINARY_ABSOLUTE if binary else ABSOLUTE
    return bool(expression.search(s)),any(marker.casefold() in s.casefold() for marker in PLACEHOLDERS)

# In image pixels and font glyph programs, arbitrary bytes can spell a colon and slash.
# Check complete printable paths there. Parsed metadata and document text use the
# strict path-prefix detector, including even short drive prefixes.
BINARY_ABSOLUTE=re.compile(r'(?i)(?<![\w.])(?:[a-z]:/(?:[a-z0-9_. ~-]+/){1,8}[a-z0-9_.~-]{3,}(?=[\s\x00"<>]|$)|'
                           r'[a-z]:/[a-z0-9_~-]+\.[a-z0-9]{2,8}(?=[\s\x00"<>]|$)|/(?:'+
                           '|'.join(PRIVATE_PREFIXES)+r')/[\w.~-]{2,}|file:/{2,}[a-z/])')

def as_texts(data):
    if data.startswith((b'\xff\xfe',b'\xfe\xff')):
        yield data.decode('utf-16','replace')
    yield data.decode('utf-8-sig','replace')
    if b'\0' in data and len(data)>2:
        for enc in ('utf-16le','utf-16be'):
            yield data.decode(enc,'replace')

def publisher_hashes(base):
    hashes=set()
    a=base/'provenance/frozen_source_objects.json'
    if a.exists():
        hashes.update(x['sha256'] for x in json.loads(a.read_text(encoding='utf-8')))
    p=base/'supplemental_fetch_manifest.csv'
    if p.exists():
        with p.open(encoding='utf-8-sig',newline='') as f:
            hashes.update(x['sha256'] for x in csv.DictReader(f))
    return hashes

def scan(base):
    base=base.resolve()
    blocks={'publisher_originals':set(),'cache_or_temp':set(),'machine_paths':set(),'unregistered_identifiers':set(),'uninspected_or_unexpected':set()}
    source_hashes=publisher_hashes(base)
    counts={'files':0,'pdfs':0,'office_packages':0,'office_members':0,'xlsx_xml_members':0}
    def inspect_text(tag,txt,*,binary=False):
        absolute,placeholder=text_flags(txt,binary=binary)
        if absolute:blocks['machine_paths'].add(tag)
        if placeholder:blocks['unregistered_identifiers'].add(tag)
    def inspect_blob(tag,data,*,binary=False):
        for text in as_texts(data):inspect_text(tag,text,binary=binary)
    def inspect_image(tag,buf):
        with Image.open(io.BytesIO(buf)) as im:
            for key,value in list(im.info.items())+list(im.getexif().items()):
                inspect_text(tag,str(key))
                if isinstance(value,bytes):inspect_blob(tag,value)
                else:inspect_text(tag,str(value))
        inspect_blob(tag,buf,binary=True)
    for p in sorted(base.rglob('*')):
        rel=p.relative_to(base); name=rel.as_posix()
        if rel.parts[0]=='.git':continue
        if p.is_symlink():
            blocks['uninspected_or_unexpected'].add(name);continue
        if bad_cache(rel):blocks['cache_or_temp'].add(name)
        if p.is_dir():continue
        counts['files']+=1
        data=p.read_bytes(); ext=p.suffix.lower()
        if SOURCE_DIRS.intersection(rel.parts) or hashlib.sha256(data).hexdigest() in source_hashes:
            blocks['publisher_originals'].add(name)
        inspect_text(name,name)
        if ext in TEXT_TYPES or not ext:
            inspect_blob(name,data)
            if ext=='.xml' and re.search(rb'<(?:\w+:)?(?:article|article-set|pmc-articleset)(?:\s|>)',data,re.I):
                blocks['publisher_originals'].add(name)
        elif ext in OFFICE or data.startswith(b'PK\x03\x04'):
            counts['office_packages']+=1
            if (ext=='.xlsx' and name!=BOOK) or (ext=='.docx' and name not in DOCUMENTS) or ext not in OFFICE or ext=='.pptx':
                blocks['uninspected_or_unexpected'].add(name)
            with ZipFile(io.BytesIO(data)) as archive:
                if archive.testzip() is not None:blocks['uninspected_or_unexpected'].add(name)
                for item in archive.infolist():
                    if item.is_dir():continue
                    nested=name+'!'+item.filename; buf=archive.read(item)
                    counts['office_members']+=1
                    if ext=='.xlsx' and item.filename.endswith(('.xml','.rels')):counts['xlsx_xml_members']+=1
                    inspect_text(nested,item.filename)
                    if item.filename.lower().endswith(('.png','.jpg','.jpeg')):
                        inspect_image(nested,buf)
                    else:
                        inspect_blob(nested,buf)
                    if item.filename.startswith(('xl/externalLinks/','word/embeddings/','xl/embeddings/')) or buf.startswith((b'%PDF-',b'PK\x03\x04')):
                        blocks['uninspected_or_unexpected'].add(nested)
                    if hashlib.sha256(buf).hexdigest() in source_hashes:blocks['publisher_originals'].add(nested)
        elif ext=='.pdf' or data.startswith(b'%PDF-'):
            counts['pdfs']+=1
            if name not in DOCUMENTS:blocks['uninspected_or_unexpected'].add(name)
            with pymupdf.open(stream=data,filetype='pdf') as pdf:
                inspect_text(name,json.dumps(pdf.metadata,ensure_ascii=False)+pdf.get_xml_metadata())
                if pdf.embfile_names():blocks['uninspected_or_unexpected'].add(name+'!embedded-files')
                for i,page in enumerate(pdf,1):
                    inspect_text(name+'!p'+str(i),page.get_text()+' '+str(page.get_links()))
                for i in range(1,pdf.xref_length()):
                    inspect_text(name+'!object',pdf.xref_object(i,compressed=False))
                    if pdf.xref_is_stream(i):
                        buf=pdf.xref_stream(i)
                        descriptor=pdf.xref_object(i,compressed=False)
                        binary=b'\0' in buf[:4096] or '/Subtype /Image' in descriptor or '/Length1 ' in descriptor
                        inspect_blob(name+'!stream',buf,binary=binary)
        elif ext in ('.png','.jpg','.jpeg'):
            inspect_image(name,data)
        else:
            blocks['uninspected_or_unexpected'].add(name)
    return {'passed':not any(blocks.values()),'inspected':counts,
            'counts':{k:len(v) for k,v in blocks.items()},'findings':{k:sorted(v) for k,v in blocks.items()}}

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--root',type=Path,default=Path.cwd())
    p.add_argument('--report',type=Path)
    args=p.parse_args(); result=scan(args.root)
    data=json.dumps(result,indent=2)+'\n'
    if args.report:
        if args.report.resolve().is_relative_to(args.root.resolve()):
            raise ValueError('Keep scanner output outside the public tree being measured.')
        args.report.write_text(data,encoding='utf-8',newline='\n')
    print(data);return 0 if result['passed'] else 1

if __name__=='__main__':
    raise SystemExit(main())
