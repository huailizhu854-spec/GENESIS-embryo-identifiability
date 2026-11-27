"""Unit tests for Operator C (MILP vs DP vs Enumeration equivalence, Kitagawa identity, batch omission)."""

from fractions import Fraction

from embryo_piaudit.operator_b import GroupB, enumerate_operator_b_allocations
from embryo_piaudit.operator_c import (
    BatchRecordC,
    KitagawaScenario,
    StratumC,
    compute_kitagawa_triple,
    reconcile_count_pairs,
    solve_batch_omission,
    solve_kitagawa_decomposition,
)


def test_kitagawa_milp_dp_enum_exact_equivalence() -> None:
    scen_a = KitagawaScenario(
        "s_a",
        (
            StratumC("g1", l0=4, y0=2, c0=5, l1=6, y1=5, c1=5),
            StratumC("g2", l0=5, y0=3, c0=4, l1=4, y1=2, c1=6),
            StratumC("g3", l0=3, y0=1, c0=3, l1=5, y1=4, c1=4),
        ),
    )
    scen_b = KitagawaScenario(
        "s_b",
        (
            StratumC("g1", l0=5, y0=3, c0=5, l1=6, y1=5, c1=5),
            StratumC("g2", l0=4, y0=2, c0=4, l1=4, y1=2, c1=6),
            StratumC("g3", l0=3, y0=1, c0=3, l1=5, y1=4, c1=4),
        ),
    )
    r_enum = solve_kitagawa_decomposition([scen_a, scen_b], H=6, method="enum")
    r_dp = solve_kitagawa_decomposition([scen_a, scen_b], H=6, method="dp")
    r_milp = solve_kitagawa_decomposition([scen_a, scen_b], H=6, method="milp")

    assert r_enum.total_allocations_across_scenarios == r_dp.total_allocations_across_scenarios
    assert r_enum.total_allocations_across_scenarios == r_milp.total_allocations_across_scenarios

    for attr in ("within_stratum_hull", "composition_hull", "total_contrast_hull"):
        h_e = getattr(r_enum, attr)
        h_d = getattr(r_dp, attr)
        h_m = getattr(r_milp, attr)
        assert h_e.lower_prop == h_d.lower_prop == h_m.lower_prop
        assert h_e.upper_prop == h_d.upper_prop == h_m.upper_prop

    # Check exact rational Kitagawa identity Delta == W + Q at every witness
    for hull in (r_milp.within_stratum_hull, r_milp.composition_hull, r_milp.total_contrast_hull):
        assert hull is not None
        for w in (hull.witness_min, hull.witness_max):
            jt = w["joint_triple_proportion_rational"]
            d_f = Fraction(jt["Delta_C"])
            w_f = Fraction(jt["W_C"])
            q_f = Fraction(jt["Q_C"])
            assert w_f + q_f == d_f


def test_kitagawa_scalable_large_cohort_no_enumeration() -> None:
    # 5 strata x 2 periods = 10 bins with H = 25 -> > 3.2 million allocations;
    # Runtime is machine dependent; this test checks exact agreement, not speed.
    scen = KitagawaScenario(
        "large_cohort",
        tuple(
            StratumC(
                f"s{k}",
                l0=10 + 2 * k,
                y0=3 + k,
                c0=12,
                l1=12 + k,
                y1=6 + k,
                c1=12,
            )
            for k in range(5)
        ),
    )
    res_milp = solve_kitagawa_decomposition([scen], H=25, method="milp")
    res_dp = solve_kitagawa_decomposition([scen], H=25, method="dp")
    assert res_milp.total_allocations_across_scenarios > 1_000_000
    assert res_milp.within_stratum_hull.lower_prop == res_dp.within_stratum_hull.lower_prop
    assert res_milp.within_stratum_hull.upper_prop == res_dp.within_stratum_hull.upper_prop
    assert res_milp.composition_hull.lower_prop == res_dp.composition_hull.lower_prop
    assert res_milp.composition_hull.upper_prop == res_dp.composition_hull.upper_prop


def test_batch_omission_closed_form_matches_enumeration() -> None:
    batches = [
        BatchRecordC("b1", period=0, l_linked=6, y_success=2, d_capacity=5),
        BatchRecordC("b2", period=0, l_linked=8, y_success=3, d_capacity=6),
        BatchRecordC("b3", period=1, l_linked=7, y_success=5, d_capacity=4),
        BatchRecordC("b4", period=1, l_linked=9, y_success=6, d_capacity=7),
    ]
    H = 7
    res = solve_batch_omission(batches, H)
    enum_groups = [GroupB(b.batch_id, b.l_linked, b.y_success, b.d_capacity) for b in batches]
    all_v = enumerate_operator_b_allocations(enum_groups, H)
    assert res.n_batch_allocations == len(all_v)

    for omit_b in batches:
        vals = []
        for v in all_v:
            l1 = sum(b.l_linked + v[b.batch_id] for b in batches if b.period == 1 and b.batch_id != omit_b.batch_id)
            y1 = sum(b.y_success for b in batches if b.period == 1 and b.batch_id != omit_b.batch_id)
            l0 = sum(b.l_linked + v[b.batch_id] for b in batches if b.period == 0 and b.batch_id != omit_b.batch_id)
            y0 = sum(b.y_success for b in batches if b.period == 0 and b.batch_id != omit_b.batch_id)
            vals.append(Fraction(y1, l1) - Fraction(y0, l0))
        hull = res.omissions[omit_b.batch_id].contrast_hull
        assert hull is not None
        assert hull.lower_prop == min(vals)
        assert hull.upper_prop == max(vals)


def test_source_reconciliation_helper() -> None:
    out = reconcile_count_pairs(
        [
            {"label": "ok", "y_a": 10, "n_a": 20, "y_b": 10, "n_b": 20},
            {"label": "diff", "y_a": 13, "n_a": 19, "y_b": 12, "n_b": 18},
        ]
    )
    assert out["n_matched"] == 1
    assert out["n_discrepant"] == 1


def test_auto_selects_exact_dp_and_certification_is_explicit() -> None:
    scenario = KitagawaScenario(
        "small", (StratumC("s", l0=4, y0=2, c0=2, l1=5, y1=3, c1=2),)
    )
    exact = solve_kitagawa_decomposition([scenario], H=2)
    numeric = solve_kitagawa_decomposition([scenario], H=2, method="milp")
    assert exact.solver_method == "dp"
    assert exact.to_dict()["optimization_certification"] == "exact_rational_optimization"
    assert numeric.to_dict()["optimization_certification"] == "numerical_milp_exact_witness_only"


def test_sparse_program_matches_constraint_definition_without_dense_intermediate() -> None:
    import numpy as np
    from scipy.sparse import csc_matrix
    from embryo_piaudit.operator_c import _build_fixed_subtotal_program

    strata = (
        StratumC("a", l0=10, y0=3, c0=3, l1=12, y1=5, c1=2),
        StratumC("b", l0=5, y0=2, c0=1, l1=7, y1=3, c1=2),
    )
    metadata, _, matrix, rhs = _build_fixed_subtotal_program(strata, 3, 2, 22, 17)
    assert isinstance(matrix, csc_matrix)
    assert matrix.nnz <= 3 * len(metadata)
    for j, (k, a, b) in enumerate(metadata):
        expected = np.array([int(k == 0), int(k == 1), a, b], dtype=float)
        np.testing.assert_array_equal(matrix[:, j].toarray().ravel(), expected)
    np.testing.assert_array_equal(rhs, [1, 1, 3, 2])


def test_invalid_milp_witness_is_rejected_not_rounded_into_feasibility() -> None:
    import numpy as np
    import pytest
    from embryo_piaudit.operator_c import _decode_milp_witness

    strata = (StratumC("a", l0=2, y0=1, c0=1, l1=2, y1=1, c1=1),)
    metadata = [(0, 0, 1), (0, 1, 0)]
    with pytest.raises(ArithmeticError, match="not binary"):
        _decode_milp_witness(np.array([0.5, 0.5]), metadata, strata, 1, 0)
    with pytest.raises(ArithmeticError, match="multiple options"):
        _decode_milp_witness(np.array([1, 1]), metadata, strata, 1, 1)
    with pytest.raises(ArithmeticError, match="exactly one"):
        _decode_milp_witness(np.array([0, 0]), metadata, strata, 0, 0)
    with pytest.raises(ArithmeticError, match="subtotal"):
        _decode_milp_witness(np.array([1, 0]), metadata, strata, 1, 0)


def test_milp_timeout_cannot_silently_remove_feasible_subtotals(monkeypatch) -> None:
    import pytest
    from types import SimpleNamespace
    import embryo_piaudit.operator_c as operator_c

    monkeypatch.setattr(
        operator_c, "milp",
        lambda **kwargs: SimpleNamespace(success=False, x=None, status=1, message="Time limit"),
    )
    scenario = KitagawaScenario(
        "small", (StratumC("s", l0=4, y0=2, c0=2, l1=5, y1=3, c1=2),)
    )
    with pytest.raises(RuntimeError, match="Time limit"):
        solve_kitagawa_decomposition([scenario], H=2, method="milp")


def test_large_auto_workload_requires_explicit_solver_choice() -> None:
    import pytest
    scenario = KitagawaScenario(
        "synthetic_large",
        tuple(StratumC(str(k), 475, 200 + k, 50, 475, 220 + k, 50) for k in range(10)),
    )
    with pytest.raises(ValueError, match="transition guard"):
        solve_kitagawa_decomposition([scenario], H=500)


def test_exact_solver_resolves_a_rational_near_tie() -> None:
    # A synthetic near tie is assessed exactly without assuming that a floating-point
    # MILP termination message certifies an exact optimum.
    scenario = KitagawaScenario(
        "near_tie",
        (
            StratumC("a", 10**12, 3*10**11, 0, 10**12, 5*10**11, 1),
            StratumC("b", 10**12, 3*10**11, 0, 10**12, 5*10**11 + 1, 1),
        ),
    )
    first = compute_kitagawa_triple(scenario.strata, [1, 0], [0, 0])[1]
    second = compute_kitagawa_triple(scenario.strata, [0, 1], [0, 0])[1]
    assert 0 < abs(first - second) < Fraction(1, 10**20)
    result = solve_kitagawa_decomposition([scenario], 1, method="dp")
    assert result.within_stratum_hull.lower_prop == min(first, second)
    assert result.within_stratum_hull.upper_prop == max(first, second)


def test_witness_vector_length_and_capacity_are_checked() -> None:
    import pytest
    strata = (StratumC("s", 2, 1, 1, 2, 1, 1),)
    with pytest.raises(ValueError, match="length"):
        compute_kitagawa_triple(strata, [], [0])
    with pytest.raises(ValueError, match="capacity"):
        compute_kitagawa_triple(strata, [2], [0])


def test_duplicate_stratum_and_scenario_labels_cannot_erase_witnesses() -> None:
    import pytest
    s = StratumC("same", 2, 1, 1, 2, 1, 1)
    with pytest.raises(ValueError, match="stratum_id must be unique"):
        KitagawaScenario("case", (s, s))
    scenario = KitagawaScenario("case", (s,))
    with pytest.raises(ValueError, match="scenario_id must be unique"):
        solve_kitagawa_decomposition([scenario, scenario], 1)
