"""Synthetic release-policy tests; these do not generate empirical audit data."""
import hashlib
import importlib.util
import io
import json
from pathlib import Path
import shutil
import zipfile

import pytest

ROOT = Path(__file__).resolve().parents[1]


def module(name):
    spec = importlib.util.spec_from_file_location(name, ROOT / 'scripts' / (name + '.py'))
    value = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(value)
    return value


FETCH = module('fetch_public_sources')
STAGING = module('build_public_staging')
REPRODUCE = module('reproduce_all')


def item(raw=b'published source', filename='table.csv'):
    sha = hashlib.sha256(raw).hexdigest()
    return {'path': f'supplemental_fetched_objects/{sha}.csv', 'sha256': sha,
            'bytes': len(raw), 'pmcid': 'PMC123', 'pmc_version': 1,
            'original_filename': filename, 'observed_url': None}


def zipped(files):
    output = io.BytesIO()
    with zipfile.ZipFile(output, 'w') as archive:
        for name, raw in files:
            archive.writestr(name, raw)
    return output.getvalue()


def test_existing_bad_source_is_not_overwritten(tmp_path):
    record = item()
    target = tmp_path / record['path']
    target.parent.mkdir()
    target.write_bytes(b'incorrect bytes')
    with pytest.raises(ValueError, match='no overwrite'):
        FETCH.acquire_one(tmp_path, record, None)
    assert target.read_bytes() == b'incorrect bytes'


def test_existing_exact_source_is_offline_idempotent(tmp_path):
    raw = b'published source'
    record = item(raw)
    target = tmp_path / record['path']
    target.parent.mkdir()
    target.write_bytes(raw)
    result = FETCH.acquire_one(tmp_path, record, None)
    assert result['status'] == 'verified_existing'
    assert target.read_bytes() == raw


def test_nested_zip_requires_exact_hash_and_skips_unsafe_paths():
    raw = b'published source'
    record = item(raw)
    archive = zipped([('../table.csv', raw), ('..\\table.csv', raw),
                      ('wrong/table.csv', b'incorrect bytes'),
                      ('bundle.zip', zipped([('tables/table.csv', raw)]))])
    assert FETCH.matching_zip_members(archive, record) == [('bundle.zip!tables/table.csv', raw)]


@pytest.mark.parametrize('url', ['http://pmc.ncbi.nlm.nih.gov/source',
                                 'https://unofficial.example/source',
                                 'https://user:password@pmc.ncbi.nlm.nih.gov/source'])
def test_only_official_secure_source_urls(url):
    with pytest.raises(ValueError, match='official HTTPS'):
        FETCH.official_url(url)


def test_redirect_rejected_before_offsite_request():
    with pytest.raises(ValueError, match='official HTTPS'):
        FETCH.OfficialRedirectHandler().redirect_request(None, None, 302, '', {}, 'https://unofficial.example/object')


def test_failed_hash_discovery_retains_no_source(tmp_path):
    class Client:
        def metadata(self, record):
            return {'pmcid': 'PMC123', 'media_urls': ['https://pmc-oa-opendata.s3.amazonaws.com/PMC123.1/table.csv']}, {}
        def get(self, url):
            return b'different source', {'url': url, 'http_status': 200}
    record = item()
    result = FETCH.acquire_one(tmp_path, record, Client())
    assert result['status'] == 'failed_exact_bytes_unavailable'
    assert not (tmp_path / record['path']).exists()
    assert not list(tmp_path.rglob('*.part'))


def test_exact_restoration_records_actual_source_receipt(tmp_path):
    raw = b'published source'
    class Client:
        def metadata(self, record):
            return {'pmcid': 'PMC123', 'license_code': 'CC-BY', 'media_urls': ['https://pmc-oa-opendata.s3.amazonaws.com/PMC123.1/table.csv']}, {}
        def get(self, url):
            return raw, {'url': url, 'http_status': 200, 'download_bytes': len(raw)}
    record = item(raw)
    result = FETCH.acquire_one(tmp_path, record, Client())
    assert result['status'] == 'restored_exact'
    assert result['http_status'] == 200
    assert (tmp_path / record['path']).read_bytes() == raw
    assert not list(tmp_path.rglob('*.part'))


def test_staging_excludes_sources_full_text_and_caches(tmp_path):
    root = tmp_path / 'release'
    root.mkdir()
    for name in ('audit_tools/audit_schema.json', 'embryo_piaudit/LICENSE', 'embryo_piaudit/pyproject.toml'):
        destination = root / name
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(ROOT / name, destination)
    fixtures = {'audits/PMC123.audit.json': '{"paper_id":"synthetic"}',
                'scripts/example.py': 'print("project code")\n',
                'provenance/frozen_source_objects.json': '[]\n',
                'provenance/round3_paper_records/PMC123.json': 'full article text',
                'downloads_full/objects/publisher.xml': 'publisher article',
                'supplemental_fetched_objects/publisher.xlsx': 'publisher workbook',
                'scripts/__pycache__/example.pyc': 'cache',
                'scripts/example.part': 'partial download',
                'audit_tools/.pytest_cache/lastfailed': 'cache',
                'Figures/.DS_Store': 'cache'}
    for name, content in fixtures.items():
        destination = root / name
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_text(content)
    stage = root / 'public_repo_staging'
    report = STAGING.build(root, stage)
    assert report['passed']
    assert (stage / 'audits/PMC123.audit.json').is_file()
    assert (stage / 'scripts/example.py').is_file()
    for name in list(fixtures)[3:]:
        assert not (stage / name).exists()
    assert STAGING.digest(stage / 'audit_tools/audit_schema.json') == STAGING.SCHEMA_SHA256
    assert (stage / 'release_files_sha256.csv').is_file()
    readme = (stage / 'README.md').read_text(encoding='utf-8')
    citation = (stage / 'CITATION.cff').read_text(encoding='utf-8')
    for token in ('PENDING_' + 'GITHUB', 'PENDING_' + 'ZENODO'):
        assert token not in readme and token not in citation
    assert 'S2_Text_QuickStart_and_Reporting_Templates' in readme
    assert 'version: "1.0.0"' in citation
    marker = json.loads((stage / 'public_repo_marker.json').read_text(encoding='utf-8'))
    assert 'git_repository_url' not in marker and 'zenodo_doi' not in marker


def test_reproduction_has_both_readers_and_preserves_canonical_pdf():
    commands = [command for _, command in REPRODUCE.steps(True)]
    scripts = [command[0] for command in commands]
    assert 'scripts/offline_replay.py' in scripts
    assert 'scripts/review_round3_sources.py' in scripts
    assert 'scripts/verify_round3_preservation.py' in scripts
    assert 'scripts/validate_round3_part_c.py' in scripts
    assert scripts.index('scripts/evaluate_round3_effective_external.py') < scripts.index('scripts/aggregate_round3.py')
    assert scripts.index('scripts/build_nonexecution_ledger.py') < scripts.index('scripts/aggregate_round3.py')
    assert not any('fetch_' in script or 'build_public_staging' in script for script in scripts)
    document = next(command for command in commands if command[0] == 'scripts/build_document.py')
    assert '--docx-only' in document
    assert not any('finalize_release' in script for script in scripts)
