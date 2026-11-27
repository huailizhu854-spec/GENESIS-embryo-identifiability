"""Synthetic release fixtures: no scientific records or observed counts are used."""
from pathlib import Path
import importlib.util
import json
import sys
import zipfile
import pytest

SCRIPTS=Path(__file__).resolve().parents[2]/'scripts'
sys.path.insert(0,str(SCRIPTS))
import finalize_release as release
import build_document as document


def make_release(tmp_path, monkeypatch):
    root=tmp_path/'synthetic_release';root.mkdir();(root/'reports').mkdir()
    (root/(release.MANUSCRIPT_STEM+'.pdf')).write_bytes(b'%PDF-synthetic-fixture\n')
    (root/'reports/corpus_summary_round3.json').write_text(json.dumps({'corpus':{
        'formal_completed_n':0,'external_completed_n':0,'candidate_n':0,'pending_n':0}}))
    # Match the current receipt contract without using any real audit data.
    # The actual path-policy validator is covered by its separate guard tests.
    for name in (release.MANUSCRIPT_STEM+'.docx',release.MANUSCRIPT_STEM+'.md',
                 'ROUND3_REPORT_ZH.md','CHANGELOG_ROUND3.md',
                 'reports/full_reproduction_receipt.json'):
        (root/name).write_text('Synthetic fixture only.\n')
    path_detail={'disposition':'passed_without_exception','excepted_component_count':0,
                 'non_exempt_local_path_residue_count':0,
                 'project_generated_local_path_residue_count':0,
                 'author_approved_exception':False}
    monkeypatch.setattr(release,'validate',lambda root:{'release_ready':True,'checks_passed':1,'checks_total':1,
        'checks':[{'check':'no_local_temporary_paths','passed':True,'detail':path_detail}]})
    return root


def test_full_and_light_archives_exclude_all_cache_classes(tmp_path,monkeypatch):
    root=make_release(tmp_path,monkeypatch)
    excluded=['.pytest_cache/readme','nested/__pycache__/module.pyc','nested/.DS_Store',
              'nested/download.part','module.pyc','module.pyo']
    for name in excluded:
        p=root/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_text('synthetic junk')
    for name in ['nested/keep.json','downloads_full/objects/source.xml','supplemental_fetched_objects/source.xlsx']:
        p=root/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_text('synthetic source')
    rows=release.make_manifest(root)
    assert not any(release.excluded(Path(r['path'])) for r in rows)
    for light in [False,True]:
        archive=tmp_path/('light.zip' if light else 'full.zip')
        release.write_archive(root,archive,audit_pack=light)
        with zipfile.ZipFile(archive) as z:
            names=z.namelist()
            assert not any(release.excluded(Path(n)) for n in names)
            assert root.name+'/nested/keep.json' in names
            assert (root.name+'/downloads_full/objects/source.xml' in names) != light


def test_package_copies_only_canonical_pdf_and_checks_actual_zip(tmp_path,monkeypatch):
    root=make_release(tmp_path,monkeypatch)
    copied=[];real_copy=release.shutil.copy2
    def copy(src,dst,*args,**kwargs):
        copied.append((Path(src),Path(dst)));return real_copy(src,dst,*args,**kwargs)
    monkeypatch.setattr(release.shutil,'copy2',copy)
    archive=tmp_path/'full.zip';receipt=tmp_path/'receipt.json';standalone=tmp_path/'single.pdf'
    result=release.package(root,archive,receipt,standalone_pdf=standalone,audit_pack=tmp_path/'light.zip')
    assert copied==[(root/(release.MANUSCRIPT_STEM+'.pdf'),standalone)]
    assert result['standalone_pdf_sha256']==result['packaged_pdf_sha256']==release.sha(standalone)
    assert json.loads(receipt.read_text())['formal_audits']==0
    assert result['audit_pack']['cache_members']==0
    assert result['source_path_policy']['author_approved_exception'] is False
    assert len(result['core_files'])==6


def test_corrupt_standalone_copy_aborts_before_receipt(tmp_path,monkeypatch):
    root=make_release(tmp_path,monkeypatch)
    def corrupt_copy(src,dst,*args,**kwargs):
        Path(dst).write_bytes(Path(src).read_bytes()+b'CORRUPTED')
    monkeypatch.setattr(release.shutil,'copy2',corrupt_copy)
    receipt=tmp_path/'receipt.json'
    with pytest.raises(AssertionError,match='PDF bytes differ'):
        release.package(root,tmp_path/'full.zip',receipt,standalone_pdf=tmp_path/'single.pdf')
    assert not receipt.exists()


def test_packaged_pdf_corruption_aborts_identity_check(tmp_path,monkeypatch):
    root=make_release(tmp_path,monkeypatch);standalone=tmp_path/'single.pdf'
    standalone.write_bytes((root/(release.MANUSCRIPT_STEM+'.pdf')).read_bytes())
    archive=tmp_path/'corrupt.zip'
    with zipfile.ZipFile(archive,'w') as z:
        z.writestr(root.name+'/'+release.MANUSCRIPT_STEM+'.pdf',b'%PDF-corrupt')
    with pytest.raises(AssertionError,match='PDF bytes differ'):
        release.assert_pdf_identity(root,archive,standalone)


def test_standalone_cannot_alias_release_pdf(tmp_path,monkeypatch):
    root=make_release(tmp_path,monkeypatch)
    with pytest.raises(ValueError,match='outside'):
        release.package(root,tmp_path/'full.zip',tmp_path/'receipt.json',
                        standalone_pdf=root/(release.MANUSCRIPT_STEM+'.pdf'))


def test_canonical_build_reuses_verified_bytes_without_second_renderer(tmp_path,monkeypatch):
    root=tmp_path/'fixture';root.mkdir();(root/'reports').mkdir()
    docx=root/'paper.docx';pdf=root/'paper.pdf';docx.write_bytes(b'synthetic docx');pdf.write_bytes(b'%PDF-synthetic')
    (root/'reports/canonical_pdf_build.json').write_text(json.dumps({
        'docx_sha256':document.file_sha256(docx),'pdf_sha256':document.file_sha256(pdf)}))
    monkeypatch.setattr(document.subprocess,'run',lambda *a,**k:pytest.fail('Second PDF render attempted'))
    assert document.build_canonical_pdf(root,docx)==pdf
    docx.write_bytes(b'changed source')
    with pytest.raises(FileExistsError,match='earlier Word source'):
        document.build_canonical_pdf(root,docx)


def test_corrupt_existing_canonical_pdf_is_not_silently_reused(tmp_path):
    root=tmp_path/'fixture';root.mkdir();(root/'reports').mkdir()
    docx=root/'paper.docx';pdf=root/'paper.pdf';docx.write_bytes(b'synthetic docx');pdf.write_bytes(b'%PDF-original')
    (root/'reports/canonical_pdf_build.json').write_text(json.dumps({
        'docx_sha256':document.file_sha256(docx),'pdf_sha256':document.file_sha256(pdf)}))
    pdf.write_bytes(b'%PDF-corrupted')
    with pytest.raises(ValueError,match='recorded digest'):
        document.build_canonical_pdf(root,docx)
