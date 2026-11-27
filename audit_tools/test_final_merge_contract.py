"""Regression gates for the author-approved final merge, not new science."""
from collections import Counter
import json
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
from verify_merge_preservation import verify


def read(name):
    return json.loads((ROOT/name).read_text())


def test_only_authorized_discrepancy_changes_and_sources_preserved():
    report=verify(ROOT)
    assert report['status']=='passed'
    assert report['accepted_round2_audits_unchanged']==44
    assert report['integer_mappings_added_or_changed']==0


def test_merged_unresolved_inventory_is_exact_and_unadjudicated():
    records=read('Data/M6_unresolved_registered_records.json')
    assert len(records)==33 and len({x['pmcid'] for x in records})==24
    assert Counter(x['discrepancy_type'] for x in records)=={
        'internal_reporting':26,'source_vs_text':7}
    assert all(x['adjudicated'] is False and x['eligible_for_error_prevalence'] is False for x in records)
    assert not any(x['pmcid']=='PMC11718296' for x in records)


def test_c_numerical_execution_is_separate_from_input_quality():
    summary=read('reports/corpus_summary_round3.json')['operators']
    assert summary['C_batch_executed_n']==2
    assert summary['C_batch_confirmed_complete_table_n']==1
    assert summary['C_batch_conditional_quality_hold_n']==1
    rows={x['pmcid']:x for x in summary['C_batch_quality_classification']}
    assert set(rows)=={'PMC13168238','PMC13065755'}
    assert rows['PMC13168238']['status']=='confirmed_complete_table'
    assert rows['PMC13065755']['quality_hold_pending_adjudication'] is True
    assert summary['D1_quality_hold_pmcids']==['PMC12828018']
    assert set(summary['D1_eligible_positive_primary_claim_pmcids'])=={'PMC12769442','PMC9527461'}
