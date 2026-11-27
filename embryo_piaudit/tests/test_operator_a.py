"""Unit tests for Operator A (unpaired developmental margins and LOEO sensitivity)."""

from fractions import Fraction
import pytest

from embryo_piaudit import DirectionStatus, StratumA, solve_operator_a, solve_operator_a_loeo


def test_operator_a_conservation_and_stratum_sharpness() -> None:
    strata = [
        StratumA("e1_g1", "1", N=20, M=15, B=12, experiment_id="e1"),
        StratumA("e2_g1", "1", N=10, M=8, B=2, experiment_id="e2"),
        StratumA("e1_g0", "0", N=20, M=18, B=16, experiment_id="e1"),
        StratumA("e2_g0", "0", N=10, M=6, B=5, experiment_id="e2"),
    ]
    res = solve_operator_a(strata)
    assert res.feasible and res.defined
    assert res.group1_overlap_bounds == (7, 14)  # e1: [7,12], e2: [0,2]
    assert res.group0_overlap_bounds == (15, 21)  # e1: [14,16], e2: [1,5]
    assert res.group1_rate_bounds == (Fraction(7, 23), Fraction(14, 23))
    assert res.group0_rate_bounds == (Fraction(15, 24), Fraction(21, 24))

    for rec in res.stratum_bounds:
        for tbl in (rec["table_at_L"], rec["table_at_U"]):
            flat = [tbl[0][0], tbl[0][1], tbl[1][0], tbl[1][1]]
            assert all(c >= 0 for c in flat)
            assert sum(flat) == rec["N"]
            assert tbl[0][0] + tbl[0][1] == rec["M"]
            assert tbl[0][0] + tbl[1][0] == rec["B"]

    # Pooling margins first must never be tighter than stratum-constrained bounds
    pooled_strata = [
        StratumA("pool_1", "1", N=30, M=23, B=14),
        StratumA("pool_0", "0", N=30, M=24, B=21),
    ]
    res_pool = solve_operator_a(pooled_strata)
    assert res_pool.contrast_hull is not None and res.contrast_hull is not None
    assert res_pool.contrast_hull.lower_prop <= res.contrast_hull.lower_prop
    assert res_pool.contrast_hull.upper_prop >= res.contrast_hull.upper_prop


def test_operator_a_infeasible_and_zero_denominator() -> None:
    bad = [
        StratumA("bad_1", "1", N=10, M=12, B=5),
        StratumA("ok_0", "0", N=10, M=8, B=5),
    ]
    res_bad = solve_operator_a(bad)
    assert not res_bad.feasible
    assert not res_bad.defined

    zero_m = [
        StratumA("z_1", "1", N=10, M=0, B=3),
        StratumA("z_0", "0", N=10, M=5, B=3),
    ]
    res_zero = solve_operator_a(zero_m)
    assert res_zero.feasible
    assert not res_zero.defined
    assert res_zero.contrast_hull is None


def test_operator_a_loeo_structure() -> None:
    strata = [
        StratumA("e1_1", "1", N=10, M=8, B=2, experiment_id="e1"),
        StratumA("e1_0", "0", N=10, M=8, B=7, experiment_id="e1"),
        StratumA("e2_1", "1", N=10, M=9, B=3, experiment_id="e2"),
        StratumA("e2_0", "0", N=10, M=9, B=8, experiment_id="e2"),
    ]
    loeo = solve_operator_a_loeo(strata)
    assert loeo["n_experiments"] == 2
    assert len(loeo["per_experiment"]) == 2
    assert len(loeo["leave_one_experiment_out"]) == 2
    assert loeo["pooled"]["contrast_hull"]["direction"] == DirectionStatus.STRICTLY_NEGATIVE.value

    with pytest.raises(ValueError, match="Duplicate stratum_id"):
        solve_operator_a([strata[0], strata[0]])
