"""Unit tests for Operator B (closed-form vs enumeration equivalence, DP count, G(q))."""

from fractions import Fraction

from embryo_piaudit.operator_b import (
    GroupB,
    compute_subtotal_recovery_profile,
    count_allocations_dp,
    enumerate_operator_b_allocations,
    solve_operator_b,
)


def test_operator_b_closed_form_matches_exhaustive_enumeration() -> None:
    configs = [
        ([GroupB("1", 5, 3, 12), GroupB("0", 9, 3, 9), GroupB("other", 51, 32, 108)], 10),
        ([GroupB("1", 12, 7, 4), GroupB("0", 10, 6, 5)], 6),
        ([GroupB("1", 8, 0, 6), GroupB("0", 7, 4, 3), GroupB("2", 5, 2, 4), GroupB("3", 4, 1, 2)], 9),
        ([GroupB("1", 15, 15, 0), GroupB("0", 12, 4, 8), GroupB("2", 10, 5, 10)], 7),
    ]
    for groups, H in configs:
        res = solve_operator_b(groups, H, focal_group_1="1", focal_group_0="0")
        enum_list = enumerate_operator_b_allocations(groups, H)
        assert res.n_feasible_allocations == len(enum_list)
        assert count_allocations_dp([g.c_unlinked_capacity for g in groups], H) == len(enum_list)

        g1 = next(g for g in groups if g.group_id == "1")
        g0 = next(g for g in groups if g.group_id == "0")
        vals = [
            Fraction(g1.y_success, g1.l_linked + a["1"])
            - Fraction(g0.y_success, g0.l_linked + a["0"])
            for a in enum_list
        ]
        assert res.contrast_hull is not None
        assert res.contrast_hull.lower_prop == min(vals)
        assert res.contrast_hull.upper_prop == max(vals)
        assert res.exact_zero_attainable == (Fraction(0) in vals)


def test_operator_b_subtotal_recovery_contraction_monotonicity() -> None:
    groups = [
        GroupB("1", 5, 3, 12),
        GroupB("0", 9, 3, 9),
        GroupB("other", 51, 32, 108),
    ]
    prof = compute_subtotal_recovery_profile(groups, 10, recover_group_id="1")
    assert prof["total_allocations_sum"] == 65
    orig_w = Fraction(prof["original_width"]["pp_rational"])
    for pt in prof["points"]:
        res_w = Fraction(pt["residual_width_pp_rational"])
        g_red = Fraction(pt["width_reduction_G_pp_rational"])
        assert res_w >= 0
        assert g_red >= 0
        assert res_w + g_red == orig_w


def test_operator_b_zero_denominator_subdomain() -> None:
    groups = [
        GroupB("1", 0, 0, 5),
        GroupB("0", 4, 2, 5),
    ]
    res_uncond = solve_operator_b(groups, 3, restrict_to_defined_denominators=False)
    assert res_uncond.feasible
    assert not res_uncond.defined
    assert len(res_uncond.undefined_configurations) == 1

    res_cond = solve_operator_b(groups, 3, restrict_to_defined_denominators=True)
    assert res_cond.feasible
    assert res_cond.defined
    assert res_cond.conditional_on_defined_denominators
    assert res_cond.n_defined_allocations == res_cond.n_feasible_allocations - 1
