"""Build the local, source-free GENESIS reporting release from the author workspace."""
import argparse
import csv
import hashlib
import importlib.metadata
import json
from pathlib import Path
import shutil
import tempfile

SCHEMA_SHA256 = '19134a04c7f20f371a280ddf32b82a321701a0775ecc6860d0449d3bac313280'
EXCLUDED = {'.work','.git','__pycache__','.pytest_cache','.DS_Store','Thumbs.db','desktop.ini'}
MAIN = 'GENESIS_Manuscript_Round7_Patched'
S2 = 'S2_Text_QuickStart_and_Reporting_Templates'
TOP = {'supplemental_fetch_manifest.csv','S1_Text.md','S1_Text.pdf'} | {
    stem + '.' + ext for stem in (MAIN,S2) for ext in ('md','docx','pdf')}
DIRS = ('scripts','audits','audit_tools','embryo_piaudit','Data','Figures','References',
        'Manuscript','adjudication','human_blind_coding','templates','provenance','reports')
SCRIPTS = set('''aggregate_round3 assess_embedded_path_conflict benchmark_operator_c build_adjudication_workbench
    build_blind_coding_package build_document build_nonexecution_ledger build_public_staging build_reporting_documents
    build_reporting_templates build_reporting_walkthrough build_round7_documents check_public_hygiene
    compute_inter_rater_agreement evaluate_round3_effective_external fetch_public_sources finalize_release fix_omml
    make_round2_figures offline_replay recompute_solver_results reference_style render_manuscript
    reporting_template_fields reporting_workbook reproduce_all reproduce_reporting_release review_round3_sources
    round3_contract round6_screening round6_supplements run_offline_tests source_path_exception
    validate_round3_part_b validate_round3_part_c verify_merge_preservation verify_merge_source_claims verify_round3_preservation'''.split())
PROVENANCE = {'frozen_source_objects.json','author_approved_source_path_exception.json','merge_accepted_gpt_manifest.csv',
              'accepted_round2_audit_hashes.json','human_blind_sample_design.json','selection_history/full_probe_records.csv'}
PROVENANCE.update('pre_merge_accepted_gpt/audits/'+p+'.audit.json' for p in ('PMC13009206','PMC13065755','PMC12828018'))
MANUSCRIPT = {'supplementary_text_template.md','Supplementary_Proofs.md','manuscript_values.json','round7_math_render_profile.xcu'}
POLICY = '''# Third-party sources

This release contains project software, project manuscripts and figures, derived audit records, evidence quotations, aggregate results, and bibliographic metadata. The MIT license applies to the software. Check the original source terms for permission to reuse each publication or supplement.

The source manifests identify the original objects by relative path, size and SHA-256. Each audit carries its source locators. Recover publisher objects separately in a private copy with the official-source recovery tool. A missing or changed source is reported as unavailable. Hash mismatches prevent substitution. Keep recovered files outside the distributed archive.
'''
CITATION = '''cff-version: 1.2.0
message: "Please cite the GENESIS methodology manuscript and this software version."
title: "GENESIS: Auditing identifiability in embryo development and transfer research"
type: software
authors:
  - given-names: Huaili
    family-names: Zhu
version: "1.0.0"
license: MIT
'''
GITIGNORE = '''.git/
.venv/
.work/
__pycache__/
.pytest_cache/
*.py[co]
*.part
*.tmp
~$*
.DS_Store
Thumbs.db
downloads_full/
downloads_run/
supplemental_fetched_objects/
local_retrieval/
public_repo_staging/
reproduction/
'''

def digest(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()

DEPENDENCIES = ('numpy', 'scipy', 'requests', 'openpyxl', 'xlrd', 'pypdf', 'PyMuPDF',
                'jsonschema', 'lxml', 'matplotlib', 'python-docx', 'pytest', 'pandas',
                'Pillow', 'setuptools', 'packaging')

def requirement_lock():
    """Record actual installed distributions, including active dependencies."""
    from packaging.requirements import Requirement
    pending = list(DEPENDENCIES)
    found = {}
    while pending:
        dist = importlib.metadata.distribution(pending.pop())
        name = dist.metadata['Name']
        if name.lower() in found:
            continue
        found[name.lower()] = (name, dist.version)
        for raw in dist.requires or []:
            req = Requirement(raw)
            if req.marker is None or req.marker.evaluate({'extra': ''}):
                pending.append(req.name)
    return '# Exact installed Python package versions; captured from the verified build environment.\n' + \
        '# External renderer/font versions are not represented by pip pins.\n' + \
        '\n'.join(f'{name}=={version}' for name, version in sorted(found.values(), key=lambda x: x[0].lower())) + '\n'


def allowed(p, reports):
    if EXCLUDED.intersection(p.parts) or p.name.endswith(('.part','.pyc','.pyo','.tmp','~')) or p.name.startswith('~$'):
        return False
    top, tail = p.parts[0], '/'.join(p.parts[1:])
    if top == 'provenance':
        return tail in PROVENANCE
    if top == 'reports':
        return tail in reports
    if top == 'scripts':
        return tail in {'example.py','public_reporting_readme.md','reporting_workbook_styles.xml'} or (p.suffix=='.py' and p.stem in SCRIPTS)
    if top == 'Manuscript':
        return tail in MANUSCRIPT
    if top == 'References':
        return p.suffix in {'.json','.csv','.md'}
    if top == 'templates':
        return (p.name.startswith('Template_') and p.suffix=='.csv') or p.name in {
            'GENESIS_Embryo_Reporting_Templates_Blank.xlsx','EXAMPLE_PMC13065755_C01_Filled.csv',
            *('QUICKSTART_FOR_EMBRYO_RESEARCHERS.'+e for e in ('md','docx','pdf'))}
    return True

def manifest(folder):
    with (folder/'release_files_sha256.csv').open(encoding='utf-8',newline='') as f:
        return {x['path']:x['sha256'] for x in csv.DictReader(f)}

def put_text(path, text):
    path.write_text(text,encoding='utf-8',newline='\n')

def populate(root, tmp):
    ledger=root/'Data/M7_manuscript_numeric_provenance.json'
    reports={'reporting_training_tube_counts.json','d1_benchmarks_exact_results.json','historical_gamma_curves.json',
             'screening_disposition_round6.csv','round1_9audits_solver_results.json'}
    if ledger.is_file():
        reports.update(x['source_file'].split('/',1)[1] for x in json.loads(ledger.read_text(encoding='utf-8'))
                       if x['source_file'].startswith('reports/'))
    def copy(source, rel):
        if source.is_symlink() or not source.resolve().is_relative_to(root):
            raise ValueError('Source must be a regular project file: '+str(rel))
        dest=tmp/rel
        dest.parent.mkdir(parents=True,exist_ok=True)
        shutil.copyfile(source,dest)
    for directory in DIRS:
        for path in sorted((root/directory).rglob('*')):
            rel=path.relative_to(root)
            if path.is_file() and allowed(rel,reports):
                copy(path,rel)
    for name in sorted(TOP):
        if (root/name).is_file():
            copy(root/name,name)
    template=root/'Manuscript/manuscript_template_patched.md'
    if template.is_file():
        copy(template,'Manuscript/manuscript_template.md')
    project=(root/'embryo_piaudit/pyproject.toml').read_text(encoding='utf-8').replace(
        'where = ["src"]','where = ["embryo_piaudit/src"]').replace(
        'testpaths = ["tests"]','testpaths = ["embryo_piaudit/tests", "audit_tools"]')
    marker={'project':'GENESIS','version':'1.0.0','schema_sha256':SCHEMA_SHA256,'publisher_sources_distributed':False}
    files={'README.md':Path(__file__).with_name('public_reporting_readme.md').read_text(encoding='utf-8'),
           'THIRD_PARTY_DATA_POLICY.md':POLICY,'CITATION.cff':CITATION,'.gitignore':GITIGNORE,
           '.gitattributes':'# Preserve audited bytes across clones, including CSV line endings.\n* -text\n',
           'pyproject.toml':project,'requirements.lock':requirement_lock(),'public_repo_marker.json':json.dumps(marker,indent=2)+'\n'}
    for name,value in files.items():
        put_text(tmp/name,value)
    copy(root/'embryo_piaudit/LICENSE','LICENSE')
    paths=sorted(x for x in tmp.rglob('*') if x.is_file())
    with (tmp/'release_files_sha256.csv').open('w',encoding='utf-8',newline='') as f:
        writer=csv.writer(f,lineterminator='\n')
        writer.writerow(['path','sha256','size_bytes'])
        for p in paths:
            writer.writerow([p.relative_to(tmp).as_posix(),digest(p),p.stat().st_size])
    return {'passed':True,'all_passed':True,'audit_count':len(list((tmp/'audits').glob('*.audit.json'))),
            'files_including_manifest':len(paths)+1,'schema_sha256':digest(tmp/'audit_tools/audit_schema.json')}

def build(root,target):
    root,target=root.resolve(),target.resolve()
    if (root/'public_repo_marker.json').exists() or not target.is_relative_to(root) or target==root:
        raise ValueError('Choose a staging subdirectory within the author workspace.')
    if digest(root/'audit_tools/audit_schema.json')!=SCHEMA_SHA256:
        raise ValueError('Frozen schema fingerprint mismatch.')
    target.parent.mkdir(parents=True,exist_ok=True)
    old={}
    if target.exists():
        if not (target/'public_repo_marker.json').is_file() or not (target/'release_files_sha256.csv').is_file():
            raise ValueError('Existing directory is not a generated reporting release.')
        old=manifest(target)
        actual={x.relative_to(target).as_posix():digest(x) for x in target.rglob('*') if x.is_file() and x!=target/'release_files_sha256.csv'}
        if any(x.is_symlink() for x in target.rglob('*')) or old!=actual:
            raise ValueError('Existing staging has local edits or new files. Choose a fresh destination.')
    with tempfile.TemporaryDirectory(prefix='build_public_',dir=target.parent) as stage:
        tmp=Path(stage).resolve()
        if tmp.parent!=target.parent or tmp==target:
            raise ValueError('Unsafe temporary staging location.')
        report=populate(root,tmp)
        new=manifest(tmp)
        if not target.exists():
            tmp.rename(target)
        else:
            for name in sorted(set(old)-set(new)):
                obsolete=(target/name).resolve()
                if not obsolete.is_relative_to(target):
                    raise ValueError('Unsafe manifest path.')
                obsolete.unlink()
            for name in [k for k in new if old.get(k)!=new[k]]+['release_files_sha256.csv']:
                dest=target/name
                dest.parent.mkdir(parents=True,exist_ok=True)
                (tmp/name).replace(dest)
    return report

def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--root',type=Path,default=Path(__file__).resolve().parents[1])
    cli.add_argument('--destination',type=Path)
    a=cli.parse_args()
    print(json.dumps(build(a.root,a.destination or a.root/'public_repo_staging'),indent=2))

if __name__=='__main__':
    main()
