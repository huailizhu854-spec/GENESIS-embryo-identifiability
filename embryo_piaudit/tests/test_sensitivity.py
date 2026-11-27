"""Independent finite-lattice checks of the corrected sensitivity models.

All fixtures here are synthetic arithmetic cases. They are not paper evidence.
"""

from fractions import Fraction
from itertools import product

import pytest

from embryo_piaudit import (
    GroupB, solve_d1_gamma_sensitivity, solve_d2_gamma_sensitivity,
    solve_operator_b, solve_operator_b_gamma_sensitivity, solve_operator_d2,
)


def _bounds(result):
    return None if result.hull is None else (result.hull.lower_prop, result.hull.upper_prop)


def _raw_d2_values(S, F, a, u, c, d, gamma):
    """Independent exhaustive completion oracle (not the endpoint optimization)."""
    b, m = S - a - u, F - c - d
    values = []
    for h, k in product(range(a, a + u + 1), range(m + 1)):
        f = c + k
        if not 0 < h + f < S + F:
            continue
        allowed = gamma is None or m == 0 or (
            k * b <= gamma * (m - k) * a and (m - k) * a <= gamma * k * b
        )
        if allowed:
            values.append(Fraction(h, h + f) - Fraction(S - h, S + F - h - f))
    return None if not values else (min(values), max(values))


def test_b_bounds_nest_and_match_unrestricted_operator() -> None:
    groups = [GroupB("1", 5, 3, 12), GroupB("0", 9, 3, 9), GroupB("other", 51, 32, 108)]
    results = [solve_operator_b_gamma_sensitivity(groups, 10, gamma=g)
               for g in (Fraction(3, 2), 4, "inf")]
    assert all(r.hull for r in results)
    assert results[0].hull.lower_prop >= results[1].hull.lower_prop >= results[2].hull.lower_prop
    assert results[0].hull.upper_prop <= results[1].hull.upper_prop <= results[2].hull.upper_prop
    base = solve_operator_b(groups, 10)
    assert _bounds(results[-1]) == (base.contrast_hull.lower_prop, base.contrast_hull.upper_prop)
    for result in results:
        for witness in (result.hull.witness_min, result.hull.witness_max):
            assert sum(witness["allocation"].values()) == 10


def test_b_zero_linked_reference_is_not_fabricated() -> None:
    groups = [GroupB("1", 0, 0, 2), GroupB("0", 2, 1, 2)]
    result = solve_operator_b_gamma_sensitivity(groups, 2, gamma=1)
    assert _bounds(result) == (Fraction(-1, 3), Fraction(-1, 3))
    assert result.conditional_on_defined_denominators
    assert result.reference_direction == "undefined"
    assert result.gamma_star_tipping_rational is None
    assert result.gamma_star_status == "reference_direction_undefined"
    assert result.model_parameters["linked_reference_proportion_rational"] is None
    unrestricted = solve_operator_b_gamma_sensitivity(groups, 2, gamma="inf")
    base = solve_operator_b(groups, 2, restrict_to_defined_denominators=True)
    assert _bounds(unrestricted) == (base.contrast_hull.lower_prop, base.contrast_hull.upper_prop)


def test_b_fixed_zero_denominator_never_divides_by_zero() -> None:
    groups = [GroupB("1", 0, 0, 2, fixed_u=0), GroupB("0", 2, 1, 2)]
    result = solve_operator_b_gamma_sensitivity(groups, 2, gamma=1)
    assert result.hull is None
    assert result.gamma_star_status == "no_defined_completions"


def test_b_zero_linked_success_impossibility_and_duplicate_groups() -> None:
    result = solve_operator_b_gamma_sensitivity([GroupB("1", 0, 1, 2), GroupB("0", 2, 1, 2)], 1)
    assert result.hull is None
    with pytest.raises(ValueError, match="Duplicate"):
        solve_operator_b_gamma_sensitivity([GroupB("1", 1, 1, 1), GroupB("1", 1, 1, 1)], 1)


def test_d1_anchors_failures_not_all_linked_units() -> None:
    result = solve_d1_gamma_sensitivity(y1=9, l1=10, y0=0, l0=10, H=11, gamma=1)
    assert result.minimum_feasible_gamma_rational == "1/1"
    assert result.hull.witness_min == {"t1": 1, "t0": 10}
    assert _bounds(result) == (Fraction(9, 11), Fraction(9, 11))
    assert result.model_parameters["linked_failures_1"] == 1
    assert result.model_parameters["linked_failures_0"] == 10


def test_d1_gamma_one_reports_nearest_lattice_point_without_relaxing() -> None:
    result = solve_d1_gamma_sensitivity(y1=1, l1=3, y0=1, l0=4, H=3, gamma=1)
    assert not result.feasible_at_gamma
    assert result.hull is None
    assert result.gamma_rational == "1/1"
    assert result.minimum_feasible_gamma_rational == "4/3"
    assert result.minimum_feasible_hull.witness_min == {"t1": 1, "t0": 2}
    assert result.minimum_feasible_hull.lower_prop == Fraction(1, 12)
    nearest = solve_d1_gamma_sensitivity(y1=1, l1=3, y0=1, l0=4, H=3, gamma="4/3")
    assert nearest.hull == result.minimum_feasible_hull


def test_d1_nearest_gamma_ties_keep_both_extrema() -> None:
    result = solve_d1_gamma_sensitivity(y1=1, l1=2, y0=0, l0=1, H=3, gamma=1)
    assert result.minimum_feasible_gamma_rational == "2/1"
    assert result.minimum_feasible_hull.lower_prop == Fraction(1, 4)
    assert result.minimum_feasible_hull.upper_prop == Fraction(1, 3)
    assert result.minimum_feasible_hull.witness_min == {"t1": 2, "t0": 1}
    assert result.minimum_feasible_hull.witness_max == {"t1": 1, "t0": 2}


def test_d1_zero_failure_references_are_explicit() -> None:
    one_zero = solve_d1_gamma_sensitivity(y1=2, l1=2, y0=1, l0=3, H=2, gamma=100)
    assert one_zero.hull.witness_min == {"t1": 0, "t0": 2}
    both_zero = solve_d1_gamma_sensitivity(y1=2, l1=2, y0=3, l0=3, H=2, gamma=1)
    assert both_zero.feasibility_status == "finite_gamma_reference_unavailable"
    assert both_zero.gamma_star_tipping_rational is None
    unrestricted = solve_d1_gamma_sensitivity(y1=2, l1=2, y0=3, l0=3, H=2, gamma="inf")
    assert _bounds(unrestricted) == (Fraction(-1, 2), Fraction(2, 5))
    no_missing = solve_d1_gamma_sensitivity(y1=2, l1=2, y0=3, l0=3, H=0, gamma=1)
    assert _bounds(no_missing) == (Fraction(0), Fraction(0))
    assert no_missing.gamma_star_status == "linked_reference_zero_no_direction_to_lose"


def test_d1_matches_independent_exhaustive_lattice() -> None:
    for y1, y0, H in product(range(3), range(3), range(5)):
        l1, l0 = 4, 3
        f1, f0 = l1 - y1, l0 - y0
        for gamma in (Fraction(1), Fraction(3, 2), Fraction(3), None):
            values = []
            for t1 in range(H + 1):
                t0 = H - t1
                if gamma is None or (t1*f0 <= gamma*t0*f1 and t0*f1 <= gamma*t1*f0):
                    values.append(Fraction(y1, l1+t1) - Fraction(y0, l0+t0))
            result = solve_d1_gamma_sensitivity(y1=y1, l1=l1, y0=y0, l0=l0, H=H, gamma=gamma)
            assert _bounds(result) == (None if not values else (min(values), max(values)))


def test_d2_with_known_both_phenotypes_in_F_can_be_strictly_positive_at_gamma_one() -> None:
    result = solve_d2_gamma_sensitivity(S_pos=10, F_neg=10, a_known_pheno_pos_in_S=8,
                                      u_unknown_in_S=0, known_pheno_pos_in_F=1,
                                      known_pheno_neg_in_F=4, gamma=1)
    assert _bounds(result) == (Fraction(30, 91), Fraction(30, 91))
    assert result.hull.witness_min["unknown_pheno_pos_in_F"] == 4
    assert result.gamma_star_tipping_rational is None
    assert result.gamma_star_status == "direction_robust_on_unrestricted_defined_set"
    assert result.reference_direction == "positive"


@pytest.mark.parametrize("a,c,d,direction", [(8, 2, 14, "positive"), (2, 14, 2, "negative")])
def test_d2_known_F_phenotypes_can_prevent_crossing_even_unrestricted(a, c, d, direction) -> None:
    result = solve_d2_gamma_sensitivity(S_pos=10, F_neg=20, a_known_pheno_pos_in_S=a,
                                      u_unknown_in_S=0, known_pheno_pos_in_F=c,
                                      known_pheno_neg_in_F=d, gamma="inf")
    assert result.reference_direction == direction
    assert result.gamma_star_tipping_rational is None
    assert result.gamma_star_status == "direction_robust_on_unrestricted_defined_set"
    assert (result.hull.lower_prop > 0) if direction == "positive" else (result.hull.upper_prop < 0)


def test_d2_tipping_is_computed_not_hardcoded_one() -> None:
    kwargs = dict(S_pos=10, F_neg=10, a_known_pheno_pos_in_S=8, u_unknown_in_S=0,
                  known_pheno_pos_in_F=1, known_pheno_neg_in_F=1)
    result = solve_d2_gamma_sensitivity(**kwargs, gamma=1)
    assert result.hull is None
    assert result.minimum_feasible_gamma_rational == "4/3"
    assert result.minimum_feasible_hull.lower_prop == Fraction(2, 15)
    assert result.gamma_star_tipping_rational == "7/4"
    assert result.gamma_star_status == "attained_finite"
    assert result.gamma_star_witness["unknown_pheno_pos_in_F"] == 7
    tipped = solve_d2_gamma_sensitivity(**kwargs, gamma="7/4")
    assert tipped.hull.lower_prop == 0
    before = solve_d2_gamma_sensitivity(**kwargs, gamma="3/2")
    assert before.hull.lower_prop > 0


def test_d2_no_missing_F_makes_gamma_irrelevant() -> None:
    kwargs = dict(S_pos=10, F_neg=10, a_known_pheno_pos_in_S=7, u_unknown_in_S=2,
                  known_pheno_pos_in_F=2, known_pheno_neg_in_F=8)
    first = solve_d2_gamma_sensitivity(**kwargs, gamma=1)
    last = solve_d2_gamma_sensitivity(**kwargs, gamma="inf")
    assert _bounds(first) == _bounds(last)
    assert first.critical_gamma_values == ("1/1",)


def test_d2_all_S_unmeasured_requires_reference_for_finite_gamma_only() -> None:
    kwargs = dict(S_pos=5, F_neg=6, a_known_pheno_pos_in_S=0, u_unknown_in_S=5,
                  known_pheno_pos_in_F=1, known_pheno_neg_in_F=1)
    finite = solve_d2_gamma_sensitivity(**kwargs, gamma=2)
    assert finite.feasibility_status == "finite_gamma_reference_unavailable"
    assert finite.gamma_star_status == "reference_distribution_unavailable"
    assert finite.hull is None
    unrestricted = solve_d2_gamma_sensitivity(**kwargs, gamma="inf")
    base = solve_operator_d2(**kwargs, restrict_to_defined_denominators=True)
    assert _bounds(unrestricted) == (base.contrast_hull.lower_prop, base.contrast_hull.upper_prop)
    no_missing_F = dict(kwargs, known_pheno_pos_in_F=3, known_pheno_neg_in_F=3)
    assert solve_d2_gamma_sensitivity(**no_missing_F, gamma=1).hull is not None


@pytest.mark.parametrize("a,expected_missing_positive", [(0, 0), (5, 4)])
def test_d2_boundary_reference_preserves_support_until_unrestricted_endpoint(a, expected_missing_positive) -> None:
    kwargs = dict(S_pos=5, F_neg=6, a_known_pheno_pos_in_S=a, u_unknown_in_S=0,
                  known_pheno_pos_in_F=1, known_pheno_neg_in_F=1)
    finite = solve_d2_gamma_sensitivity(**kwargs, gamma=1000)
    assert finite.hull.witness_min["unknown_pheno_pos_in_F"] == expected_missing_positive
    assert finite.hull.witness_max["unknown_pheno_pos_in_F"] == expected_missing_positive
    unrestricted = solve_d2_gamma_sensitivity(**kwargs, gamma="inf")
    assert unrestricted.hull.width_prop > finite.hull.width_prop


def test_d2_initially_unidentified_is_not_called_collapse() -> None:
    result = solve_d2_gamma_sensitivity(S_pos=10, F_neg=10, a_known_pheno_pos_in_S=4,
                                      u_unknown_in_S=2, known_pheno_pos_in_F=1,
                                      known_pheno_neg_in_F=1, gamma=1)
    assert result.hull.lower_prop < 0 < result.hull.upper_prop
    assert result.reference_direction == "not_strictly_identified"
    assert result.gamma_star_status == "not_identified_at_minimum_feasible_gamma"
    assert result.gamma_star_tipping_rational == "1/1"  # Computed from this fixture, not a constant.


def test_d2_endpoint_optimization_matches_full_completion_grid() -> None:
    # Complete small grid includes zero reference cells, known positive and
    # negative F, undefined phenotype groups, and multiple missing S units.
    for S, F in ((3, 4), (4, 3)):
        for a in range(S + 1):
            for u in range(S - a + 1):
                for c in range(F + 1):
                    for d in range(F - c + 1):
                        if S - u == 0 and F - c - d > 0:
                            continue  # Explicit unavailable-reference case tested separately.
                        previous = None
                        for gamma in (Fraction(1), Fraction(3, 2), Fraction(3), None):
                            kwargs = dict(S_pos=S, F_neg=F, a_known_pheno_pos_in_S=a,
                                          u_unknown_in_S=u, known_pheno_pos_in_F=c,
                                          known_pheno_neg_in_F=d)
                            result = solve_d2_gamma_sensitivity(**kwargs, gamma=gamma)
                            expected = _raw_d2_values(S, F, a, u, c, d, gamma)
                            assert _bounds(result) == expected
                            if previous is not None and expected is not None:
                                assert previous[0] >= expected[0]
                                assert previous[1] <= expected[1]
                            previous = expected
                        base = solve_operator_d2(**kwargs, restrict_to_defined_denominators=True)
                        assert _bounds(result) == (None if base.contrast_hull is None else
                                                   (base.contrast_hull.lower_prop, base.contrast_hull.upper_prop))


@pytest.mark.parametrize("gamma", [False, 0, "1/2", -1, float("nan")])
def test_invalid_gamma_rejected(gamma) -> None:
    with pytest.raises((TypeError, ValueError)):
        solve_d1_gamma_sensitivity(y1=1, l1=3, y0=1, l0=4, H=3, gamma=gamma)


def test_decimal_gamma_is_not_binary_fraction() -> None:
    result = solve_d1_gamma_sensitivity(y1=1, l1=3, y0=1, l0=4, H=3, gamma=1.5)
    assert result.gamma_rational == "3/2"


def test_invalid_count_denominators_rejected() -> None:
    with pytest.raises(ValueError):
        solve_d1_gamma_sensitivity(y1=0, l1=0, y0=1, l0=4, H=3, gamma=1)
    with pytest.raises(TypeError):
        solve_d1_gamma_sensitivity(y1=True, l1=3, y0=1, l0=4, H=3, gamma=1)
