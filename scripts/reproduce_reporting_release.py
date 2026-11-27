"""Check the reporting release offline. --full also replays exact publisher objects in scratch."""
import argparse
import csv
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import shutil
import subprocess
import sys
import tempfile

from build_public_staging import SCHEMA_SHA256
from build_reporting_templates import NAMES, build
from fetch_public_sources import expected_objects, safe_path

MAIN = 'GENESIS_Manuscript_Round7_Patched.md'
PUBLIC_GUIDES = ('templates/EXAMPLE_PMC13065755_C01_Filled.csv','templates/QUICKSTART_FOR_EMBRYO_RESEARCHERS.md',
                 'S2_Text_QuickStart_and_Reporting_Templates.md')
OFFLINE = '''import runpy, socket, sys
def blocked(*args,**kwargs):
    raise RuntimeError("Network disabled during release replay")
socket.socket.connect = socket.socket.connect_ex = socket.create_connection = blocked
from pathlib import Path
sys.argv=sys.argv[1:]
sys.path.insert(0,str(Path(sys.argv[0]).resolve().parent))
runpy.run_path(sys.argv[0],run_name="__main__")
'''

def digest(p):
    with p.open('rb') as f:
        return hashlib.file_digest(f,'sha256').hexdigest()

def same(a,b):
    if digest(a)!=digest(b):
        raise ValueError('Byte mismatch: '+b.name)

def read(p):
    return json.loads(p.read_text(encoding='utf-8'))

def verify_manifest(root):
    files=[]
    with (root/'release_files_sha256.csv').open(encoding='utf-8',newline='') as f:
        for row in csv.DictReader(f):
            name=row['path']
            rel=PurePosixPath(name)
            if rel.is_absolute() or '..' in rel.parts or '\\' in name or name in files:
                raise ValueError('Invalid or duplicate release path.')
            p=root/name
            if not p.resolve().is_relative_to(root) or p.is_symlink() or p.stat().st_size!=int(row['size_bytes']) or digest(p)!=row['sha256']:
                raise ValueError('Frozen release mismatch: '+name)
            files.append(name)
    if digest(root/'audit_tools/audit_schema.json')!=SCHEMA_SHA256:
        raise ValueError('Schema fingerprint mismatch.')
    return files

def execute(root,name,*args):
    env=dict(os.environ, PYTHONUTF8='1',PYTHONDONTWRITEBYTECODE='1',
             PYTHONPATH=str(root/'embryo_piaudit/src')+os.pathsep+str(root/'scripts'))
    subprocess.run([sys.executable,'-B','-X','utf8','-c',OFFLINE,'scripts/'+name,*map(str,args)],
                   cwd=root,env=env,check=True)

def check_guides(root,tmp):
    blank=tmp/'blank';blank.mkdir()
    build(blank)
    for name in NAMES:
        same(blank/name,root/'templates'/name)
    target=tmp/'guides'
    execute(root,'build_reporting_walkthrough.py','--output-dir',target)
    for name in PUBLIC_GUIDES:
        same(target/name,root/name)

def verify_full(root,source,work,files):
    for name in files:
        target=work/name;target.parent.mkdir(parents=True,exist_ok=True)
        shutil.copyfile(root/name,target)
    shutil.copyfile(root/'release_files_sha256.csv',work/'release_files_sha256.csv')
    objects=expected_objects(root)
    for row in objects:
        p=safe_path(source,row['path'])
        if not p.is_file() or p.stat().st_size!=row['bytes'] or digest(p)!=row['sha256']:
            raise ValueError('Required exact publisher object unavailable: '+row['path'])
        local=safe_path(work,row['path']);local.parent.mkdir(parents=True,exist_ok=True)
        shutil.copyfile(p,local)
    if len(objects)!=197:
        raise ValueError('Unexpected recovery-manifest inventory.')
    execute(work,'run_offline_tests.py','--root','.')
    check_guides(work,work)
    reads=(('offline_replay.py','offline_replay_all.json'),('review_round3_sources.py','independent_source_replay_all.json'))
    for command,name in reads:
        observed=work/('replayed_'+name)
        execute(work,command,'--root','.','--scope','all','--report',observed)
        if read(observed)!=read(root/'reports'/name):
            raise ValueError('Source replay diverged: '+name)
    execute(work,'recompute_solver_results.py','--root','.')
    for name in ('all_audits_solver_results.json','historical_5_cases_recalculation.json'):
        path='reports/'+name
        if read(work/path)!=read(root/path):
            raise ValueError('Recomputed scientific result differs: '+name)
        # M7 fingerprints include the original JSON serialization, including line endings.
        shutil.copyfile(root/path,work/path)
    execute(work,'render_manuscript.py','--edition','Round7')
    same(work/'GENESIS_Manuscript_Round7.md',root/MAIN)
    for name in ('S1_Text.md','Data/M7_manuscript_numeric_provenance.csv'):
        same(work/name,root/name)
    return len(objects)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--root',type=Path,default=Path(__file__).resolve().parents[1])
    p.add_argument('--full',action='store_true')
    p.add_argument('--source-root',type=Path,help='Existing private directory holding the exact objects at their manifest paths.')
    a=p.parse_args();root=a.root.resolve();files=verify_manifest(root)
    if a.source_root and not a.full:p.error('--source-root is used with --full.')
    with tempfile.TemporaryDirectory(prefix='genesis_release_check_') as directory:
        tmp=Path(directory);check_guides(root,tmp)
        result={'passed':True,'manifest_files':len(files),'blank_artifacts':len(NAMES),'regenerated_guide_files':len(PUBLIC_GUIDES)}
        if a.full:
            work=tmp/'replay';work.mkdir()
            result['verified_and_replayed_source_objects']=verify_full(root,(a.source_root or root).resolve(),work,files)
            result['manuscript_s1_and_m7_csv_byte_identical']=True
        print(json.dumps(result,indent=2))

if __name__=='__main__':
    main()
