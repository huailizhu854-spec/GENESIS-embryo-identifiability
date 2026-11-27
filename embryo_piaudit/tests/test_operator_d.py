"""Unit tests for Operator D1 (masking thresholds) and Operator D2 (missing phenotypes)."""

from fractions import Fraction

from embryo_piaudit import solve_operator_d1, solve_operator_d2


def test_operator_d1_edge_cases_and_enumeration() -> None:
    # Standard positive benchmark verified internally against full enumeration
    res = solve_operator_d1(n1=30, y1=18, n0=28, y0=10, verify_by_enumeration_up_to=5000)
    assert res.feasible and res.strictly_positive_full_benchmark
    assert res.kappa_id is not None and res.kappa_link is not None
    assert res.kappa_id <= res.kappa_link

    # Zero successes in control arm -> neither kappa_id nor kappa_link is attainable
    res_y0_zero = solve_operator_d1(n1=15, y1=8, n0=15, y0=0)
    assert res_y0_zero.strictly_positive_full_benchmark
    assert res_y0_zero.kappa_id is None
    assert res_y0_zero.kappa_link is None

    # 100% success in intervention arm -> kappa_id attained, kappa_link unattained
    res_full_y1 = solve_operator_d1(n1=10, y1=10, n0=12, y0=5)
    assert res_full_y1.strictly_positive_full_benchmark
    assert res_full_y1.kappa_id is not None
    assert res_full_y1.kappa_link is None

    # Null / negative benchmark -> prerequisite not met
    res_neg = solve_operator_d1(n1=20, y1=5, n0=20, y0=10)
    assert res_neg.feasible
    assert not res_neg.strictly_positive_full_benchmark
    assert res_neg.kappa_id is None


def test_operator_d2_grid_equivalence_and_tightening() -> None:
    S, F = 25, 20
    a, u = 8, 5
    res_wide = solve_operator_d2(
        S_pos=S, F_neg=F, a_known_pheno_pos_in_S=a, u_unknown_in_S=u
    )
    assert res_wide.feasible and res_wide.defined and res_wide.contrast_hull is not None

    # Exhaustive check over (h, f)
    grid_vals = [
        Fraction(h, h + f) - Fraction(S - h, S + F - h - f)
        for h in range(a, a + u + 1)
        for f in range(0, F + 1)
    ]
    assert res_wide.contrast_hull.lower_prop == min(grid_vals)
    assert res_wide.contrast_hull.upper_prop == max(grid_vals)

    # Tightening with known phenotype labels in F must shrink or preserve the hull
    res_tight = solve_operator_d2(
        S_pos=S,
        F_neg=F,
        a_known_pheno_pos_in_S=a,
        u_unknown_in_S=u,
        known_pheno_pos_in_F=4,
        known_pheno_neg_in_F=6,
    )
    assert res_tight.contrast_hull is not None
    assert res_tight.contrast_hull.lower_prop >= res_wide.contrast_hull.lower_prop
    assert res_tight.contrast_hull.upper_prop <= res_wide.contrast_hull.upper_prop


def test_operator_d2_zero_denominator_boundary() -> None:
    # a = 0 allows (h=0, f=0) -> zero phenotype-positive denominator
    res_uncond = solve_operator_d2(
        S_pos=10, F_neg=10, a_known_pheno_pos_in_S=0, u_unknown_in_S=3
    )
    assert res_uncond.feasible
    assert not res_uncond.defined
    assert {"h": 0, "f": 0} in res_uncond.undefined_configurations

    res_sub = solve_operator_d2(
        S_pos=10,
        F_neg=10,
        a_known_pheno_pos_in_S=0,
        u_unknown_in_S=3,
        restrict_to_defined_denominators=True,
    )
    assert res_sub.feasible and res_sub.defined
    assert res_sub.conditional_on_defined_denominators
