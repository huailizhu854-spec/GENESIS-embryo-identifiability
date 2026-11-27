"""Workbenches preserve unresolved evidence and cannot manufacture human review."""
import csv
from collections import Counter
import hashlib
import json
from pathlib import Path
import sys

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
from build_adjudication_workbench import CATEGORIES, HUMAN_COLUMNS, canonical, prohibit_human_overwrite


def records():
    path = ROOT / 'adjudication/adjudication_workbench.json'
    if not path.exists():
        pytest.skip('Generated adjudication workbench is not configured in this source-only checkout')
    return json.loads(path.read_text())['records']


def test_all_registered_records_preserved_with_exact_original_pointer():
    rows = records()
    actual = {}
    for path in (ROOT / 'audits').glob('*.audit.json'):
        audit = json.loads(path.read_text())
        values = audit['operator_inputs']['operator_C_batch_and_reconciliation']['source_discrepancies']
        for index, record in enumerate(values):
            actual[(audit['metadata']['pmcid'], index)] = record
    assert len(rows) == len(actual) == 33
    assert len({r['PMCID'] for r in rows}) == 24
    assert Counter(r['original_discrepancy_type'] for r in rows) == {'internal_reporting':26, 'source_vs_text':7}
    for row in rows:
        index = int(row['original_json_pointer'].rsplit('/', 1)[1])
        assert row['original_record'] == actual[(row['PMCID'], index)]
        assert row['original_record_sha256'] == hashlib.sha256(canonical(row['original_record']).encode()).hexdigest()
        assert row['original_audit_sha256'] == hashlib.sha256((ROOT / row['original_audit_path']).read_bytes()).hexdigest()
    assert sum(r['record_origin'] == 'accepted_round2_record' for r in rows) == 25
    assert all(r['PMCID'] != 'PMC11718296' for r in rows)
    indexed={r['record_id']:r for r in rows}
    assert indexed['PMC13009206:C:01']['original_discrepancy_type']=='internal_reporting'
    assert indexed['PMC13009206:C:02']['ai_preliminary_category']=='Cat_A_Cohort_Or_Scope_Difference'
    assert indexed['PMC13065755:C:02']['ai_preliminary_category']=='Cat_B_Arithmetic_Or_Data_Inconsistency'
    assert 'Fig.5' in indexed['PMC13065755:C:01']['ai_preliminary_reason_zh']
    assert 'Fig.6' not in indexed['PMC13065755:C:01']['ai_preliminary_reason_zh']


def test_unresolved_status_and_short_quotes_do_not_imply_human_verdict():
    rows = records()
    for row in rows:
        assert all(row[k] == '' for k in HUMAN_COLUMNS)
        assert row['adjudication_status'] == 'unresolved_pending_human_review'
        assert row['eligible_for_adjudicated_error_prevalence'] is False
        assert row['ai_preliminary_category'] in CATEGORIES.values()
        for side in ('a', 'b'):
            blocks = row['side_'+side]['quote_blocks']
            assert 0 < sum(len(b['verbatim_anchor'].split()) for b in blocks) <= 25
            assert all(b['replay'] == {'primary_reader': True, 'independent_second_reader': True} for b in blocks)
    with (ROOT / 'adjudication/adjudication_workbench.csv').open(encoding='utf-8-sig',newline='') as stream:
        flat = list(csv.DictReader(stream))
    assert len(flat) == len(rows)
    assert all(r[k] == '' for r in flat for k in HUMAN_COLUMNS)


def test_calculations_and_blank_cells_remain_distinct_from_observations():
    rows = {r['record_id']: r for r in records()}
    for row in rows.values():
        assert all(c['new_observed_count_created'] is False for c in row['audit_calculations'])
    for rid in ('PMC12807875:C:01','PMC12807875:C:02','PMC9643329:C:01'):
        assert 'cardinality' in rows[rid]['side_b']['value_basis']
    x = rows['PMC9636173:C:02']
    cells = {c['cell']:c for e in x['side_b']['scope_evidence'] for c in e.get('source_cell_snapshot',[])}
    assert cells['B23']['value'] == 46 and cells['B31']['value'] == 40
    assert any('only in C:G' in s for s in x['workbench_qualifications'])
    currie = rows['PMC9643329:C:01']
    cells = [c for e in currie['side_b']['scope_evidence'] if e['sheet'] == 'Figure 6B' for c in e['source_cell_snapshot']]
    assert all(c['value'] is None for c in cells if c['cell'] in ('D40','E40','F40','D41','E41','F41'))
    for rid in ('PMC13168238:C:02','PMC13680382:C:01'):
        assert 'hypothetical' in ' '.join(rows[rid]['workbench_qualifications'])


def test_existing_human_verdict_cannot_be_overwritten(tmp_path):
    path = tmp_path / 'review.csv'
    path.write_text('human_final_verdict,human_reviewer_id,signed_date\n,,\n')
    prohibit_human_overwrite(path)
    for index in range(3):
        values = ['','','']; values[index] = 'human-entered'
        path.write_text(','.join(HUMAN_COLUMNS)+'\n'+','.join(values)+'\n')
        with pytest.raises(ValueError, match='Refusing to overwrite'):
            prohibit_human_overwrite(path)
