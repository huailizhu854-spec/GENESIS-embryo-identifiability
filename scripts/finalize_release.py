#!/usr/bin/env python3
"""Validate, hash and package the completed Round 3 release without touching baselines."""
from pathlib import Path
import argparse, csv, hashlib, json, re, shutil, zipfile


SCHEMA_SHA='19134a04c7f20f371a280ddf32b82a321701a0775ecc6860d0449d3bac313280'
EXCLUDED_PARTS={'__pycache__','.pytest_cache'}
EXCLUDED_SUFFIXES={'.pyc','.pyo','.part'}
EXCLUDED_NAMES={'.DS_Store'}
AUDITPACK_OMITTED_PARTS={'downloads_run','downloads_full','supplemental_fetched_objects','standards'}
MANUSCRIPT_STEM='GENESIS_Manuscript_Round3'
TEXT_SUFFIXES={'.py','.md','.json','.csv','.tsv','.txt','.log','.toml','.yaml','.yml','.xml','.svg','.patch','.html','.rels'}


def sha(path):
    with Path(path).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()


def excluded(path):
    """One cache exclusion policy for manifest, full release and AuditPack."""
    path=Path(path)
    return (any(part in EXCLUDED_PARTS for part in path.parts)
            or path.name in EXCLUDED_NAMES or path.suffix.lower() in EXCLUDED_SUFFIXES)


def files(root, *, audit_pack=False):
    root=Path(root)
    return sorted(p for p in root.rglob('*') if p.is_file() and not excluded(p.relative_to(root))
                  and not (audit_pack and any(x in AUDITPACK_OMITTED_PARTS for x in p.relative_to(root).parts)))


def write_json(path,value):
    path.write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')


def make_manifest(root):
    target=root/'release_files_sha256.csv'
    rows=[{'path':p.relative_to(root).as_posix(),'sha256':sha(p),'size_bytes':p.stat().st_size}
          for p in files(root) if p!=target]
    with target.open('w',newline='',encoding='utf-8') as f:
        w=csv.DictWriter(f,fieldnames=['path','sha256','size_bytes']);w.writeheader();w.writerows(rows)
    return rows


def path_review(root):
    # Public URL components are not local paths and must not alter archived sources.
    path_names=('workspace','mnt','home','Users','root')
    transient=('upload','output')
    legacy_workspace_token='c660'+'81923533'
    pattern=re.compile(r'/(?:'+'|'.join(path_names)+r')(?:/|\b)|(?<![A-Za-z_])(?:'+'|'.join(transient)+r')/')
    url_pattern=re.compile(r'https?://[^\s<>"\]\)]+')
    hits=[];public_url_hits=[];checked=0
    def scan(label,text):
        nonlocal checked
        checked+=1
        for url in url_pattern.findall(text):
            if pattern.search(url):public_url_hits.append({'file':label,'classification':'unaltered_public_URL_component'})
        clean=url_pattern.sub('<public-url>',text)
        for i,line in enumerate(clean.splitlines(),1):
            if pattern.search(line) or legacy_workspace_token in line:
                hits.append({'file':label,'line':i,'classification':'prohibited_local_path_residue'})
    for p in files(root):
        label=p.relative_to(root).as_posix()
        if p.suffix in TEXT_SUFFIXES:scan(label,p.read_text(encoding='utf-8',errors='replace'))
        elif p.suffix in {'.docx','.xlsx','.xlsm','.zip'}:
            with zipfile.ZipFile(p) as z:
                for name in z.namelist():
                    if Path(name).suffix in TEXT_SUFFIXES:scan(label+'::'+name,z.read(name).decode('utf-8',errors='replace'))
        elif p.suffix=='.xls':
            import xlrd
            workbook=xlrd.open_workbook(p)
            for sheet in workbook.sheets():
                scan(label+'::'+sheet.name,'\n'.join(str(v)for row in range(sheet.nrows)for v in sheet.row_values(row)if isinstance(v,str)))
        elif p.suffix=='.pdf':
            import fitz
            # The source corpus includes complex vector PDFs that exceed the
            # primary reader's content-stream safety budget. Inspect every page
            # with an independent native-text engine; never skip that source.
            with fitz.open(p) as d:
                scan(label+'::metadata',str(d.metadata))
                scan(label+'::text','\n'.join(page.get_text('text') for page in d))
    return {'local_path_residue_count':len(hits),'hits':hits,'text_components_scanned':checked,
            'pdf_text_scan_engine':'PyMuPDF; all PDF pages and metadata inspected',
            'legitimate_public_URL_components_retained':len(public_url_hits),'public_URL_records':public_url_hits}


def validate(root):
    def read(p):return json.loads((root/p).read_text())
    checks=[]
    def check(name,value,detail=None):
        checks.append({'check':name,'passed':bool(value),'detail':detail})
    summary=read('reports/corpus_summary_round3.json');corpus=summary['corpus']
    check('frozen_schema_byte_identity',sha(root/'audit_tools/audit_schema.json')==SCHEMA_SHA,SCHEMA_SHA)
    check('exact_53_audit_files',len(list((root/'audits').glob('*.audit.json')))==53)
    check('candidate_completed_pending_external_partition',(corpus['candidate_n'],corpus['formal_completed_n'],corpus['pending_n'],corpus['external_completed_n'])==(53,53,0,51))
    for name in ('all','round3'):
        r=read(f'reports/offline_replay_{name}.json')
        check('offline_source_replay_'+name,r['all_passed'] and r['total_failed']==0 and r['network_block_selftest_passed'],
              {'checks':r['total_checks'],'passed':r['total_passed'],'audit_count':r['audit_count'],'integer_mappings':r['integer_mappings_replayed']})
    p=read('reports/part_b_independent_review.json')
    check('exact_round3_scope_and_second_reader_replay',p['passed'] and p['scope']['exact_expected_set'],p['summary'])
    independent=read('reports/independent_source_replay_all.json')
    check('all_53_independent_replays_bound_to_current_audits',
          independent['passed'] and independent['scope']['audit_count']==53 and
          independent['summary']['hard_defect_count']==0 and
          all(sha(root/f"audits/{x['pmcid']}.audit.json")==x['audit_sha256'] for x in independent['papers']),
          independent['summary'])
    cgate=read('reports/part_c_gate.json')
    check('part_c_completed_human_fields_unfilled',cgate['status']=='passed' and
          not cgate['human_coding_completed'] and not cgate['human_adjudication_completed'],cgate)
    inventory=read('reports/evidence_preservation_review.json')['summary']
    check('old_evidence_preserved',inventory['all_original_count_evidence_preserved'] and inventory['all_original_discrepancies_preserved_with_declared_path_corrections_only'] and inventory['unexplained_json_pointer_changes']==0,inventory)
    arc=read('reports/source_archive_completeness.json')
    check('physical_source_archive_complete',arc['all_hashes_match'] and arc['all_supplemental_objects_manifested'] and arc['frozen_archives_unchanged'],arc)
    test=(root/'reports/pytest_final.log').read_text();match=re.search(r'(\d+) passed in ([0-9.]+)s',test)
    check('configured_offline_pytest_passed',match is not None and not re.search(r'\d+ (?:failed|error|skipped)',test),{'passed':int(match[1]) if match else None})
    fig=read('reports/figures_reproducibility.json')
    check('figure_double_build_and_help',fig['all_passed'],{k:fig[k] for k in ['checks_passed','checks_total','artifact_count','figure_file_count']})
    manuscript=read('reports/manuscript_render_validation.json')
    check('manuscript_current_source',manuscript['manuscript_sha256']==sha(root/'GENESIS_Manuscript_Round3.md'))
    check('main_references_closed_and_verified_methods_sufficient',manuscript['all_main_references_cited'] and manuscript['verified_methods_references_cited']>=25 and manuscript['supplementary_catalogue_separate'],manuscript)
    numeric=read('Data/M7_manuscript_numeric_provenance.json')
    check('manuscript_numeric_sources_current',all(sha(root/x['source_file'])==x['source_sha256'] for x in numeric),{'mapped_values':len(numeric)})
    math=read('reports/word_math_verification.json')
    check('editable_word_math_current',math['numeric_tokens_unchanged'] and not math['equations_rasterized'] and math['output_sha256']==sha(root/'GENESIS_Manuscript_Round3.docx'),{'native_equations':math['native_equation_count']})
    sci=read('reports/manuscript_final_scientific_review.json')
    check('final_scientific_review',sci.get('all_passed') is True,sci.get('overall_disposition'))
    canonical=read('reports/canonical_pdf_build.json')
    check('canonical_pdf_bound_to_current_word_source',
          canonical['docx_sha256']==sha(root/'GENESIS_Manuscript_Round3.docx') and
          canonical['pdf_sha256']==sha(root/'GENESIS_Manuscript_Round3.pdf'),canonical)
    doc=read('reports/final_document_verification.json')
    check('final_document_text_and_visual_review',doc['all_passed'] and doc['pdf_sha256']==sha(root/'GENESIS_Manuscript_Round3.pdf') and doc['docx_sha256']==sha(root/'GENESIS_Manuscript_Round3.docx'),doc)
    replay=read('reports/full_reproduction_receipt.json')
    check('full_copy_reproduction',replay['status']=='passed' and replay['protected_input_bytes_unchanged'] and all(x['identical']for x in replay['core_result_comparisons']) and replay['published_artifacts_byte_identical'])
    replay_artifacts={x['path']:x for x in replay['artifact_comparisons']}
    check('reproduction_receipt_is_round3_and_current',replay['source_hash_checks'].get('audit_count')==53 and
          all(name in replay_artifacts and replay_artifacts[name]['identical'] and
              replay_artifacts[name]['reproduced_sha256']==sha(root/name)
              for name in (MANUSCRIPT_STEM+'.md',MANUSCRIPT_STEM+'.pdf')))
    from source_path_exception import apply_author_exception
    portable=apply_author_exception(root,path_review(root))
    check('no_local_temporary_paths',portable['path_policy_passed'],portable)
    check('nonempty_regular_delivered_files',all(p.stat().st_size>0 for p in files(root)))
    review={'release_ready':all(x['passed']for x in checks),'checks_passed':sum(x['passed']for x in checks),'checks_total':len(checks),'checks':checks}
    write_json(root/'reports/final_release_validation.json',review)
    return review


def write_archive(root, destination, *, audit_pack=False):
    """Write a stable-timestamp ZIP; both deliverable forms use the same filter."""
    root=Path(root).resolve();destination=Path(destination).resolve()
    if destination.is_relative_to(root):
        raise ValueError('Archive must be outside the delivered directory')
    if destination.exists():
        raise FileExistsError('Use a new archive filename')
    with zipfile.ZipFile(destination,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=6) as archive:
        for path in files(root,audit_pack=audit_pack):
            info=zipfile.ZipInfo(root.name+'/'+path.relative_to(root).as_posix(),(1980,1,1,0,0,0))
            info.compress_type=zipfile.ZIP_DEFLATED;info.external_attr=0o644<<16
            archive.writestr(info,path.read_bytes())
    with zipfile.ZipFile(destination) as archive:
        if any(excluded(Path(name)) for name in archive.namelist()):
            raise AssertionError('Cache or temporary file leaked into archive')
        if archive.testzip() is not None:
            raise AssertionError('Archive CRC verification failed')
    return destination


def assert_pdf_identity(root, archive_path, standalone_pdf):
    """Compare the actual external file, canonical file and compressed member.

    This check deliberately reads all three byte streams. A precomputed Boolean
    or a hash of the root file labelled as an external hash cannot satisfy it.
    """
    root=Path(root).resolve();standalone_pdf=Path(standalone_pdf).resolve()
    canonical=root/(MANUSCRIPT_STEM+'.pdf')
    if standalone_pdf.is_relative_to(root) or standalone_pdf==canonical:
        raise ValueError('Standalone PDF must be a separate file outside the release root')
    with zipfile.ZipFile(archive_path) as archive:
        packaged=archive.read(root.name+'/'+canonical.name)
    original=canonical.read_bytes();external=standalone_pdf.read_bytes()
    # Explicit raises remain active under python -O, unlike bare assert alone.
    if original != packaged or external != packaged:
        raise AssertionError('Standalone, canonical and packaged PDF bytes differ; receipt refused')
    original_hash=hashlib.sha256(original).hexdigest()
    external_hash=hashlib.sha256(external).hexdigest()
    packaged_hash=hashlib.sha256(packaged).hexdigest()
    if not original_hash==external_hash==packaged_hash:
        raise AssertionError('PDF digest identity check failed; receipt refused')
    assert external_hash==packaged_hash
    return {'canonical_pdf_sha256':original_hash,'standalone_pdf_sha256':external_hash,
            'packaged_pdf_sha256':packaged_hash,'standalone_pdf_equals_packaged_pdf':True}


def package(root,destination,receipt_path, *, standalone_pdf=None,audit_pack=None):
    root=Path(root).resolve();destination=Path(destination).resolve();receipt_path=Path(receipt_path).resolve()
    canonical=root/(MANUSCRIPT_STEM+'.pdf')
    standalone_pdf=Path(standalone_pdf).resolve() if standalone_pdf else destination.parent/canonical.name
    outputs=[destination,receipt_path,standalone_pdf]+([Path(audit_pack).resolve()] if audit_pack else [])
    if len(set(outputs))!=len(outputs) or any(p.is_relative_to(root) for p in outputs):
        raise ValueError('All delivery outputs must be distinct and outside the release root')
    if any(p.exists() for p in outputs):
        raise FileExistsError('Use new archive, standalone PDF, AuditPack and receipt filenames')
    review=validate(root)
    if not review['release_ready']:
        raise ValueError('Release checks failed: '+','.join(x['check']for x in review['checks']if not x['passed']))
    if not canonical.is_file():
        raise FileNotFoundError('Canonical PDF must be built in the release root before packaging')
    rows=make_manifest(root);target=root/'release_files_sha256.csv'
    write_archive(root,destination)
    with zipfile.ZipFile(destination) as archive:
        mismatches=[]
        for row in rows:
            data=archive.read(root.name+'/'+row['path'])
            if len(data)!=row['size_bytes'] or hashlib.sha256(data).hexdigest()!=row['sha256']:
                mismatches.append(row['path'])
        manifest_identical=archive.read(root.name+'/'+target.name)==target.read_bytes()
        members=len(archive.namelist());crc_error=archive.testzip()
    if mismatches or not manifest_identical or crc_error is not None:
        raise AssertionError('ZIP content validation failed; receipt refused')
    # The external single-file deliverable is ALWAYS copied, never re-rendered.
    shutil.copy2(canonical,standalone_pdf)
    pdf_identity=assert_pdf_identity(root,destination,standalone_pdf)
    light=None
    if audit_pack:
        audit_pack=write_archive(root,Path(audit_pack).resolve(),audit_pack=True)
        # A light package also contains the exact same canonical manuscript.
        assert_pdf_identity(root,audit_pack,standalone_pdf)
        with zipfile.ZipFile(audit_pack) as archive:
            light={'archive_filename':audit_pack.name,'archive_sha256':sha(audit_pack),
                   'archive_bytes':audit_pack.stat().st_size,'archive_regular_file_count':len(archive.namelist()),
                   'excluded_source_directories':sorted(AUDITPACK_OMITTED_PARTS),
                   'cache_members':sum(excluded(Path(n)) for n in archive.namelist())}
    corpus=json.loads((root/'reports/corpus_summary_round3.json').read_text(encoding='utf-8'))['corpus']
    receipt={'release_ready':True,
      'archive_filename':destination.name,'archive_sha256':sha(destination),'archive_bytes':destination.stat().st_size,
      'archive_regular_file_count':members,'manifest_records':len(rows),'manifest_self_excluded':True,
      'manifest_sha256':sha(target),'manifest_member_mismatches':len(mismatches),'mismatch_paths':mismatches,
      'zip_crc_errors':crc_error,'packaged_manifest_byte_identical':manifest_identical,
      **pdf_identity,'standalone_pdf_filename':standalone_pdf.name,
      'validation_checks_passed':review['checks_passed'],'validation_checks_total':review['checks_total'],
      'source_path_policy':{k:next(x['detail']for x in review['checks']if x['check']=='no_local_temporary_paths')[k]
          for k in ('disposition','excepted_component_count','non_exempt_local_path_residue_count',
                    'project_generated_local_path_residue_count','author_approved_exception')},
      'cache_member_count':sum(excluded(Path(p.relative_to(root))) for p in files(root)),
      'core_files':[{ 'path':name, 'bytes':(root/name).stat().st_size, 'sha256':sha(root/name)}
          for name in (MANUSCRIPT_STEM+'.pdf',MANUSCRIPT_STEM+'.docx',MANUSCRIPT_STEM+'.md',
                       'ROUND3_REPORT_ZH.md','CHANGELOG_ROUND3.md','reports/full_reproduction_receipt.json')],
      'formal_audits':corpus['formal_completed_n'],'external_audits':corpus['external_completed_n'],
      'evidence_availability_candidates':corpus['candidate_n'],'pending_audits':corpus['pending_n'],
      'pytest_log':'reports/pytest_final.log','offline_replay_log':'reports/offline_replay_all.log',
      'full_reproduction_receipt':'reports/full_reproduction_receipt.json','audit_pack':light,
      'limits':['Independent human coding and agreement statistics remain pending.',
                'Human adjudication fields remain blank until signed review.',
                'Public GitHub and Zenodo deposition remain pending.']}
    # No external receipt can be written unless the actual delivered bytes passed.
    assert_pdf_identity(root,destination,standalone_pdf)
    write_json(receipt_path,receipt)
    print(json.dumps(receipt,ensure_ascii=False,indent=2))
    return receipt


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root',type=Path,default=Path(__file__).resolve().parents[1])
    parser.add_argument('--manifest-only',action='store_true',help='Create the prerequisite manifest before isolated reproduction')
    parser.add_argument('--validate-only',action='store_true')
    parser.add_argument('--archive',type=Path)
    parser.add_argument('--receipt',type=Path)
    parser.add_argument('--standalone-pdf',type=Path,help='External copy of the canonical PDF, never re-rendered')
    parser.add_argument('--audit-pack',type=Path,help='Optional light ZIP using the same cache exclusion policy')
    args=parser.parse_args();root=args.root.resolve()
    if args.manifest_only:print(json.dumps({'manifest_records':len(make_manifest(root))}))
    elif args.validate_only:
        result=validate(root);print(json.dumps(result,ensure_ascii=False,indent=2));raise SystemExit(0 if result['release_ready']else 1)
    elif args.archive and args.receipt:
        package(root,args.archive,args.receipt,standalone_pdf=args.standalone_pdf,audit_pack=args.audit_pack)
    else:parser.error('Choose --manifest-only, --validate-only, or both --archive and --receipt')
