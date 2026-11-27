"""Regression and CLI tests for positive-claim D1 benchmarks (PMC9527461 & PMC12769442)."""

from __future__ import annotations

import os
from pathlib import Path
import pytest

from embryo_piaudit import evaluate_audit_file, solve_operator_d1
from embryo_piaudit.cli import main as cli_main


def test_positive_claim_d1_benchmarks_exact_thresholds() -> None:
    # 1. PMC9527461: Progesterone vaginal tablets (83/243) vs No progesterone (59/245)
    r_952 = solve_operator_d1(n1=243, y1=83, n0=245, y0=59)
    d_952 = r_952.to_dict(digits=2)
    assert d_952["full_contrast"]["pp_rounded"] == "+10.07"
    assert r_952.kappa_id == 43
    assert r_952.kappa_link == 73
    assert r_952.kappa_id_witness is not None
    assert r_952.kappa_id_witness["generator_mask_m"] == {"m1": 0, "m0": 43, "H": 43}

    # 2. PMC12769442: Utrogestan oil capsules (4026/11753) vs Cyclogest pessaries (1715/6170)
    r_127 = solve_operator_d1(n1=11753, y1=4026, n0=6170, y0=1715)
    d_127 = r_127.to_dict(digits=2)
    assert d_127["full_contrast"]["pp_rounded"] == "+6.46"
    assert r_127.kappa_id == 816
    assert r_127.kappa_link == 1164
    from fractions import Fraction
    assert r_127.enumerated_mask_patterns == (11753 - 4026 + 1) * (6170 - 1715 + 1) == 34435968
    assert d_127["kappa_id_witness"]["auditor_min_contrast"]["proportion_rational"] == str(Fraction(4026, 12569) - Fraction(1715, 5354))
    assert d_127["kappa_id_witness"]["auditor_min_contrast"]["pp_rounded"] == "-0.001"
    assert r_127.kappa_id_witness is not None
    assert r_127.kappa_id_witness["generator_mask_m"] == {"m1": 0, "m0": 816, "H": 816}

    # 3. Archived prior null benchmark PMC13650144 (221/550 vs 214/562 -> kappa_id = 15)
    r_136 = solve_operator_d1(n1=550, y1=221, n0=562, y0=214)
    assert r_136.kappa_id == 15


def test_audit_json_runner_and_cli_help(capsys: pytest.CaptureFixture[str]) -> None:
    with pytest.raises(SystemExit) as exc:
        cli_main(["--help"])
    assert exc.value.code == 0
    captured = capsys.readouterr()
    assert "embryo-piaudit" in captured.out

    rc = cli_main(["run-d1", "--y1", "83", "--n1", "243", "--y0", "59", "--n0", "245"])
    assert rc == 0
    out_d1 = capsys.readouterr().out
    assert '"kappa_id": 43' in out_d1
    assert '"kappa_link": 73' in out_d1

    p1 = os.environ.get("GENESIS_BENCHMARK_PMC9527461")
    p2 = os.environ.get("GENESIS_BENCHMARK_PMC12769442")
    if p1 and p2 and Path(p1).is_file() and Path(p2).is_file():
        ev1 = evaluate_audit_file(p1)
        ev2 = evaluate_audit_file(p2)
        assert ev1["operators"]["D"]["D1"]["kappa_id"] == 43
        assert ev1["operators"]["D"]["D1"]["kappa_link"] == 73
        assert ev2["operators"]["D"]["D1"]["kappa_id"] == 816
        assert ev2["operators"]["D"]["D1"]["kappa_link"] == 1164
