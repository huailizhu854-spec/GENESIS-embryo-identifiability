"""Regression tests running embryo_piaudit on the 9 Round 1 formal .audit.json files."""

from __future__ import annotations

from fractions import Fraction
from pathlib import Path

import pytest

from embryo_piaudit import evaluate_audit_file

AUDITS_DIR = Path(__file__).resolve().parents[2] / "audits"


@pytest.mark.skipif(not AUDITS_DIR.is_dir(), reason="Round 1 audits directory not adjacent")
def test_round1_external_operator_a_and_d1_pmc9636173() -> None:
    res = evaluate_audit_file(AUDITS_DIR / "PMC9636173.audit.json")
    op_a = res["operators"]["A"]["pooled"]
    assert op_a["feasible"] is True
    assert op_a["group1_totals"] == {"N": 184, "M": 61, "B": 42}
    assert op_a["group0_totals"] == {"N": 250, "M": 188, "B": 168}
    assert op_a["group1_overlap_bounds"] == [0, 42]
    assert op_a["group0_overlap_bounds"] == [106, 168]
    assert op_a["contrast_hull"]["lower"]["pp_rounded"] == "-89.36"
    assert op_a["contrast_hull"]["upper"]["pp_rounded"] == "+12.47"
    assert op_a["contrast_hull"]["direction"] == "unidentified_spans_zero"

    op_d1 = res["operators"]["D"]["D1"]
    assert op_d1["strictly_positive_full_benchmark"] is False
    assert op_d1["full_contrast"]["pp_rounded"] == "-44.37"
    assert op_d1["kappa_id"] is None


@pytest.mark.skipif(not AUDITS_DIR.is_dir(), reason="Round 1 audits directory not adjacent")
def test_round1_external_operator_c_kitagawa_and_d1_pmc13168238() -> None:
    res = evaluate_audit_file(AUDITS_DIR / "PMC13168238.audit.json")
    kit = res["operators"]["C"]["kitagawa"]
    assert kit["feasible"] is True
    assert kit["H_unlinked_known_failures"] == 0
    # Exact Kitagawa identity W_C + Q_C = Delta_C on 32/94 vs 22/99 (= 50/423 -> +11.82 pp)
    w_q = Fraction(kit["within_stratum_W_hull"]["lower"]["proportion_rational"])
    q_q = Fraction(kit["composition_Q_hull"]["lower"]["proportion_rational"])
    d_q = Fraction(kit["total_Delta_hull"]["lower"]["proportion_rational"])
    assert w_q + q_q == d_q
    assert d_q == Fraction(32, 94) - Fraction(22, 99)
    assert kit["within_stratum_W_hull"]["lower"]["pp_rounded"] == "+12.08"
    assert kit["composition_Q_hull"]["lower"]["pp_rounded"] == "-0.26"
    assert kit["total_Delta_hull"]["lower"]["pp_rounded"] == "+11.82"

    op_d1 = res["operators"]["D"]["D1"]
    assert op_d1["full_contrast"]["pp_rounded"] == "+1.49"
    assert op_d1["kappa_id"] == 5
    assert op_d1["kappa_link"] == 9


@pytest.mark.skipif(not AUDITS_DIR.is_dir(), reason="Round 1 audits directory not adjacent")
def test_round1_external_operator_d1_pmc13680382_and_all_nine_loadable() -> None:
    res = evaluate_audit_file(AUDITS_DIR / "PMC13680382.audit.json")
    op_d1 = res["operators"]["D"]["D1"]
    assert op_d1["full_contrast"]["pp_rounded"] == "+2.68"
    assert op_d1["kappa_id"] == 1
    assert op_d1["kappa_link"] == 1

    # The release now contains additional rounds; retain the exact Round 1 scope.
    ids = ("PMC11377718", "PMC9643329", "PMC9636173", "PMC13168238", "PMC12000469", "PMC10866708", "PMC9755531", "PMC11711444", "PMC13680382")
    audit_files = [AUDITS_DIR / (pmcid + ".audit.json") for pmcid in ids]
    assert all(p.is_file() for p in audit_files)
    for af in audit_files:
        out = evaluate_audit_file(af)
        assert set(out["operators"].keys()) == {"A", "B", "C", "D"}
