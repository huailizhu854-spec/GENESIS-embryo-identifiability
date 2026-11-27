"""Regression tests for unit-preserving audit adapters and diagnostic masks."""
import importlib.util
import json
from pathlib import Path

import pytest

from embryo_piaudit.audit_runner import evaluate_audit_document
from embryo_piaudit.operator_d import solve_operator_d1
from embryo_piaudit.sensitivity import solve_d1_gamma_sensitivity


ROOT = Path(__file__).resolve().parents[2]


def test_nonpositive_benchmark_curve_does_not_create_collapse_threshold():
    spec = importlib.util.spec_from_file_location('round2_results', ROOT / 'scripts/recompute_solver_results.py')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    result = solve_operator_d1(n1=132, y1=0, n0=32, y0=18).to_dict()
    curve = module.d1_curve_spec(result, ['1', '20', 'inf'], solve_d1_gamma_sensitivity)
    assert result['kappa_id'] is None
    assert result['strictly_positive_full_benchmark'] is False
    assert result['kappa_id_status'] == 'not_applicable_nonpositive_full_contrast'
    assert curve['generator_mask'] == {'m1': 1, 'm0': 1, 'H': 2}
    assert curve['reduced_inputs'] == {'y1': 0, 'l1': 131, 'y0': 18, 'l0': 31, 'H': 2}
    assert curve['mode'] == 'diagnostic_mask_without_positive_direction_threshold'
    # Explicit integer infeasibility at Gamma=1 must not be replaced by a fake zero.
    assert curve['points'][0]['feasible_at_gamma'] is False
    assert curve['points'][0]['minimum_feasible_gamma_rational'] == '131/13'
    assert curve['points'][-1]['feasible_at_gamma'] is True
    assert curve['points'][-1]['hull']['direction'] == 'strictly_negative'


def test_ready_c_requires_explicit_complete_table_scope():
    document = json.loads((ROOT / 'audits/PMC13168238.audit.json').read_text())
    c = document['operator_inputs']['operator_C_batch_and_reconciliation']
    c['reason'] = 'No explicit unresolved-failure scope supplied.'
    with pytest.raises(ValueError, match='explicit H=0'):
        evaluate_audit_document(document)


def test_complete_table_c_cannot_silently_absorb_positive_failure_capacity():
    document = json.loads((ROOT / 'audits/PMC13168238.audit.json').read_text())
    c = document['operator_inputs']['operator_C_batch_and_reconciliation']
    c['batches_and_strata'][0]['c0'] = 1
    with pytest.raises(ValueError, match='Nonzero C capacities'):
        evaluate_audit_document(document)
