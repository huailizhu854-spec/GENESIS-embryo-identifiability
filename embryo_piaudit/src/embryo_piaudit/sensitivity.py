"""Exact finite-cohort sensitivity sets with explicitly stated selection restrictions.

Gamma is a restriction on an allocation or a missing-phenotype distribution. It
is not a restriction on the effect being bounded. Strict integer feasibility is
retained: a nearest feasible lattice point is reported separately and is never
relabeled as satisfying Gamma=1. ``gamma='inf'`` removes the restriction; with
zero-cell reference distributions it is a separate, possibly discontinuous,
unrestricted endpoint rather than the limit of all finite Gamma values.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from fractions import Fraction
from typing import Any, Sequence

from .operator_b import GroupB, solve_operator_b
from .operator_d import solve_operator_d2
from .types import IntervalHull, ensure_strict_nonneg_int, round_fraction_decimal


def _rational(value: Fraction | None) -> str:
    return "inf" if value is None else f"{value.numerator}/{value.denominator}"


@dataclass(frozen=True)
class GammaSensitivityResult:
    """Exact interval and reference-dependent sign-loss threshold.

    ``feasible_at_gamma=False`` is qualified by ``feasibility_status``. In
    particular, an unavailable reference distribution is not a proof that the
    scientific model is infeasible. Tipping is computed relative to the linked
    contrast for B/D1 and the minimum-feasible-Gamma hull for D2. None of these
    fields asserts that a paper made a positive primary claim.
    """

    operator_context: str
    gamma_rational: str
    feasible_at_gamma: bool
    hull: IntervalHull | None
    gamma_star_tipping_rational: str | None
    gamma_star_tipping_float: float | None
    gamma_star_status: str
    sensitivity_model: str = ""
    feasibility_status: str = ""
    model_parameters: dict[str, Any] = field(default_factory=dict)
    minimum_feasible_gamma_rational: str | None = None
    minimum_feasible_hull: IntervalHull | None = None
    reference_direction: str = "undefined"
    gamma_star_witness: dict[str, Any] | None = None
    critical_gamma_values: tuple[str, ...] = ()
    conditional_on_defined_denominators: bool = False
    note: str = ""

    def to_dict(self, *, digits: int = 2) -> dict[str, Any]:
        return {
            "operator_context": self.operator_context,
            "gamma": self.gamma_rational,
            "feasible_at_gamma": self.feasible_at_gamma,
            "hull": self.hull.to_dict(digits=digits) if self.hull else None,
            "gamma_star_tipping_rational": self.gamma_star_tipping_rational,
            "gamma_star_tipping_float": self.gamma_star_tipping_float,
            "gamma_star_status": self.gamma_star_status,
            "sensitivity_model": self.sensitivity_model,
            "feasibility_status": self.feasibility_status,
            "model_parameters": self.model_parameters,
            "minimum_feasible_gamma_rational": self.minimum_feasible_gamma_rational,
            "minimum_feasible_hull": self.minimum_feasible_hull.to_dict(digits=digits)
            if self.minimum_feasible_hull else None,
            "reference_direction": self.reference_direction,
            "gamma_star_witness": self.gamma_star_witness,
            "critical_gamma_values": list(self.critical_gamma_values),
            "conditional_on_defined_denominators": self.conditional_on_defined_denominators,
            "note": self.note,
        }


def _parse_gamma(gamma: Fraction | int | float | str | None) -> Fraction | None:
    """Return None for the unrestricted endpoint, or an exact rational >=1.

    Decimal floats are interpreted by their decimal string, not their binary
    expansion. Pass a Fraction or rational string for an unambiguous exact input.
    """
    if gamma is None or gamma == "inf" or gamma == float("inf"):
        return None
    if isinstance(gamma, bool):
        raise TypeError("Gamma must be a number, not bool")
    value = Fraction(str(gamma)) if isinstance(gamma, float) else Fraction(gamma)
    if value < 1:
        raise ValueError(f"Sensitivity parameter Gamma must be >=1, got {gamma}")
    return value


def _required_gamma(left: int, right: int) -> Fraction | None:
    """Smallest Gamma satisfying left<=Gamma*right and its reciprocal.

    None means no finite Gamma. A 0/0 cross-product restriction is vacuous;
    callers separately identify genuinely unavailable reference distributions.
    """
    if left == right == 0:
        return Fraction(1)
    if left == 0 or right == 0:
        return None
    return max(Fraction(left, right), Fraction(right, left))


@dataclass(frozen=True)
class _Point:
    value: Fraction
    required_gamma: Fraction | None
    witness: dict[str, Any]


def _hull(points: Sequence[_Point]) -> IntervalHull | None:
    if not points:
        return None
    lower = min(points, key=lambda p: p.value)
    upper = max(points, key=lambda p: p.value)
    return IntervalHull(lower.value, upper.value, lower.witness, upper.witness)


def _direction(value: Fraction | None) -> str:
    if value is None:
        return "undefined"
    return "positive" if value > 0 else "negative" if value < 0 else "zero"


def _summarize(
    points: Sequence[_Point],
    gamma: Fraction | None,
    *,
    operator_context: str,
    sensitivity_model: str,
    model_parameters: dict[str, Any],
    linked_reference: Fraction | None = None,
    reference_from_minimum_hull: bool = False,
    conditional: bool = False,
    note: str = "",
) -> GammaSensitivityResult:
    finite_values = sorted({p.required_gamma for p in points if p.required_gamma is not None})
    infinite_needed = any(p.required_gamma is None for p in points)
    critical = tuple(_rational(v) for v in finite_values) + (("inf",) if infinite_needed else ())
    min_gamma = finite_values[0] if finite_values else None
    minimum_points = [p for p in points if p.required_gamma == min_gamma]
    minimum_hull = _hull(minimum_points)
    admissible = list(points) if gamma is None else [
        p for p in points if p.required_gamma is not None and p.required_gamma <= gamma
    ]
    hull = _hull(admissible)
    ref_direction = _direction(linked_reference)
    if reference_from_minimum_hull:
        if minimum_hull is None:
            ref_direction = "undefined"
        elif minimum_hull.lower_prop > 0:
            ref_direction = "positive"
        elif minimum_hull.upper_prop < 0:
            ref_direction = "negative"
        else:
            ref_direction = "not_strictly_identified"

    threshold: Fraction | None = None
    threshold_text: str | None = None
    threshold_witness: dict[str, Any] | None = None
    if not points:
        threshold_status = "no_defined_completions"
    elif ref_direction == "undefined":
        threshold_status = "reference_direction_undefined"
    elif ref_direction == "zero":
        threshold_status = "linked_reference_zero_no_direction_to_lose"
    elif ref_direction == "not_strictly_identified":
        threshold_text = _rational(min_gamma)
        threshold = min_gamma
        threshold_status = "not_identified_at_minimum_feasible_gamma"
        threshold_witness = {
            "lower": minimum_hull.witness_min,
            "upper": minimum_hull.witness_max,
        } if minimum_hull else None
    else:
        flips = [p for p in points if (p.value <= 0 if ref_direction == "positive" else p.value >= 0)]
        finite_flips = [p for p in flips if p.required_gamma is not None]
        if finite_flips:
            best = min(finite_flips, key=lambda p: p.required_gamma)
            threshold = best.required_gamma
            threshold_text = _rational(threshold)
            threshold_status = "attained_finite"
            threshold_witness = dict(best.witness)
        elif flips:
            threshold_text = "inf"
            threshold_status = "requires_unrestricted_endpoint"
            threshold_witness = dict(flips[0].witness)
        else:
            threshold_status = "direction_robust_on_unrestricted_defined_set"

    return GammaSensitivityResult(
        operator_context=operator_context,
        gamma_rational=_rational(gamma),
        feasible_at_gamma=hull is not None,
        hull=hull,
        gamma_star_tipping_rational=threshold_text,
        gamma_star_tipping_float=float(round_fraction_decimal(threshold, digits=8))
        if threshold is not None else None,
        gamma_star_status=threshold_status,
        sensitivity_model=sensitivity_model,
        feasibility_status="defined_feasible" if hull else "no_defined_completion_at_requested_gamma",
        model_parameters=model_parameters,
        minimum_feasible_gamma_rational=_rational(min_gamma) if points else None,
        minimum_feasible_hull=minimum_hull,
        reference_direction=ref_direction,
        gamma_star_witness=threshold_witness,
        critical_gamma_values=critical,
        conditional_on_defined_denominators=conditional,
        note=note,
    )


def _unanchored(
    *,
    operator_context: str,
    gamma: Fraction | None,
    unrestricted_hull: IntervalHull | None,
    sensitivity_model: str,
    model_parameters: dict[str, Any],
    conditional: bool,
    note: str,
) -> GammaSensitivityResult:
    return GammaSensitivityResult(
        operator_context=operator_context,
        gamma_rational=_rational(gamma),
        feasible_at_gamma=gamma is None and unrestricted_hull is not None,
        hull=unrestricted_hull if gamma is None else None,
        gamma_star_tipping_rational=None,
        gamma_star_tipping_float=None,
        gamma_star_status="reference_distribution_unavailable",
        sensitivity_model=sensitivity_model,
        feasibility_status="unrestricted_defined_set" if gamma is None and unrestricted_hull
        else "finite_gamma_reference_unavailable",
        model_parameters=model_parameters,
        conditional_on_defined_denominators=conditional,
        note=note,
    )


def solve_operator_b_gamma_sensitivity(
    groups: Sequence[GroupB],
    H: int,
    *,
    gamma: Fraction | int | float | str | None = None,
    focal_group_1: str = "1",
    focal_group_0: str = "0",
) -> GammaSensitivityResult:
    """Bound allocation odds among unlinked eligible candidates, not effect odds.

    For focal allocations u1,u0 and capacities c1,c0 the restriction is
    u1*(c0-u0) <= Gamma*u0*(c1-u1), and the reciprocal inequality.
    A zero linked denominator leaves the linked-only reference sign undefined;
    it is never replaced by a fabricated denominator of one. Bounds are then
    still available over completions with both focal denominators positive,
    with that conditioning explicitly reported and no sign-loss threshold.
    """
    g_value = _parse_gamma(gamma)
    base = solve_operator_b(
        groups, H, focal_group_1=focal_group_1, focal_group_0=focal_group_0,
        restrict_to_defined_denominators=True, enumerate_if_at_most=0,
    )
    params = {"H": H, "focal_group_1": focal_group_1, "focal_group_0": focal_group_0}
    if not base.feasible or not base.defined:
        return _summarize([], g_value, operator_context="Operator_B",
                          sensitivity_model="candidate_failure_allocation_odds",
                          model_parameters=params, note=base.reason)
    by_id = {g.group_id: g for g in groups}
    g1, g0 = by_id[focal_group_1], by_id[focal_group_0]
    other = [g for g in groups if g.group_id not in (focal_group_1, focal_group_0)]
    fixed_other = sum(g.fixed_u for g in other if g.fixed_u is not None)
    free_other = [g for g in other if g.fixed_u is None]
    capacity_other = sum(g.c_unlinked_capacity for g in free_other)
    remainder = H - fixed_other
    lo1 = g1.fixed_u if g1.fixed_u is not None else 0
    hi1 = g1.fixed_u if g1.fixed_u is not None else min(g1.c_unlinked_capacity, remainder)
    lo0 = g0.fixed_u if g0.fixed_u is not None else 0
    hi0 = g0.fixed_u if g0.fixed_u is not None else min(g0.c_unlinked_capacity, remainder)
    linked = (Fraction(g1.y_success, g1.l_linked) - Fraction(g0.y_success, g0.l_linked)) \
        if g1.l_linked > 0 and g0.l_linked > 0 else None
    params.update({"linked_denominator_1": g1.l_linked, "linked_denominator_0": g0.l_linked,
                   "capacity_1": g1.c_unlinked_capacity, "capacity_0": g0.c_unlinked_capacity,
                   "linked_reference_proportion_rational": _rational(linked) if linked is not None else None})
    points: list[_Point] = []
    for u1 in range(lo1, hi1 + 1):
        for u0 in range(max(lo0, remainder - capacity_other - u1), min(hi0, remainder - u1) + 1):
            if g1.l_linked + u1 == 0 or g0.l_linked + u0 == 0:
                continue
            allocation = {g.group_id: g.fixed_u for g in other if g.fixed_u is not None}
            residual = remainder - u1 - u0
            for group in free_other:
                take = min(group.c_unlinked_capacity, residual)
                allocation[group.group_id] = take
                residual -= take
            assert residual == 0
            allocation.update({focal_group_1: u1, focal_group_0: u0})
            value = Fraction(g1.y_success, g1.l_linked + u1) - Fraction(g0.y_success, g0.l_linked + u0)
            required = _required_gamma(u1 * (g0.c_unlinked_capacity - u0),
                                       u0 * (g1.c_unlinked_capacity - u1))
            points.append(_Point(value, required, {"u1": u1, "u0": u0, "allocation": allocation}))
    return _summarize(
        points, g_value, operator_context="Operator_B",
        sensitivity_model="candidate_failure_allocation_odds", model_parameters=params,
        linked_reference=linked, conditional=base.conditional_on_defined_denominators,
        note="Strict integer Gamma restriction; the minimum feasible hull is reported separately. "
             "An empty candidate pool imposes no between-pool odds restriction. "
             "No linked-only sign or tipping threshold is inferred when a linked denominator is zero.",
    )


def solve_d1_gamma_sensitivity(
    *, y1: int, l1: int, y0: int, l0: int, H: int,
    gamma: Fraction | int | float | str | None = None,
) -> GammaSensitivityResult:
    """Restrict hidden-to-linked FAILURE allocation ratios on the integer lattice.

    Write f1=l1-y1 and f0=l0-y0. For t1+t0=H require
    t1*f0 <= Gamma*t0*f1 and t0*f1 <= Gamma*t1*f0.
    The exact proportional allocation is H*f1/(f1+f0). If no integer t1
    satisfies Gamma=1, the requested hull is empty and the minimum feasible
    Gamma and its witness/hull are returned separately. Thus no rounded point
    is misrepresented as satisfying equality. Zero f1=f0 with H>0 leaves the
    finite-Gamma reference unavailable, while the unrestricted set remains valid.
    """
    for name, value in (("y1", y1), ("l1", l1), ("y0", y0), ("l0", l0), ("H", H)):
        ensure_strict_nonneg_int(value, name)
    if l1 == 0 or l0 == 0 or y1 > l1 or y0 > l0:
        raise ValueError("D1 requires positive linked denominators and 0<=y_g<=l_g")
    g_value = _parse_gamma(gamma)
    f1, f0 = l1 - y1, l0 - y0
    params = {"y1": y1, "l1": l1, "linked_failures_1": f1,
              "y0": y0, "l0": l0, "linked_failures_0": f0, "H": H}
    points = []
    for t1 in range(H + 1):
        t0 = H - t1
        points.append(_Point(Fraction(y1, l1 + t1) - Fraction(y0, l0 + t0),
                             _required_gamma(t1 * f0, t0 * f1), {"t1": t1, "t0": t0}))
    if f1 + f0 == 0 and H > 0:
        return _unanchored(
            operator_context="Operator_D1_auditor", gamma=g_value,
            unrestricted_hull=_hull(points), sensitivity_model="hidden_to_linked_failure_ratio",
            model_parameters=params, conditional=False,
            note="Both linked failure counts are zero; a finite missing-failure ratio reference "
                 "cannot be inferred. Gamma=inf reports the unrestricted allocation set.",
        )
    return _summarize(
        points, g_value, operator_context="Operator_D1_auditor",
        sensitivity_model="hidden_to_linked_failure_ratio", model_parameters=params,
        linked_reference=Fraction(y1, l1) - Fraction(y0, l0),
        note="No lattice rounding is applied to Gamma. The minimum feasible Gamma and exact "
             "nearest hull are supplied separately. A zero linked failure count preserves its "
             "support at every finite Gamma; Gamma=inf explicitly removes this restriction.",
    )


def solve_d2_gamma_sensitivity(
    *, S_pos: int, F_neg: int, a_known_pheno_pos_in_S: int, u_unknown_in_S: int,
    known_pheno_pos_in_F: int = 0, known_pheno_neg_in_F: int = 0,
    gamma: Fraction | int | float | str | None = None,
) -> GammaSensitivityResult:
    """Shift missing-F phenotype odds relative to the OBSERVED phenotyped S group.

    Let a be observed phenotype-positive in S, b=S-u-a observed negative in S,
    c,d known positive/negative in F, and m=F-c-d unmeasured in F. A completion
    is h=a+x (0<=x<=u), f=c+k (0<=k<=m). The sensitivity restriction is
        k*b <= Gamma*(m-k)*a,  (m-k)*a <= Gamma*k*b.
    It constrains only unmeasured F phenotypes relative to observed S phenotypes;
    known F phenotypes are never reassigned and unknown S phenotypes remain
    unrestricted. It therefore does not constrain the outcome-phenotype effect
    odds ratio. Transportability from observed S is an additional assumption,
    not a consequence of the data or a missing-at-random claim for unknown S.

    Gamma=1 need not be integer-feasible or yield a zero effect. If m=0 the
    sensitivity restriction is vacuous. If a+b=0 and m>0 a finite-Gamma model
    lacks a reference and is marked unavailable. For a=0 or b=0 finite Gamma
    preserves reference support; the unrestricted endpoint releases it.
    """
    g_value = _parse_gamma(gamma)
    base = solve_operator_d2(
        S_pos=S_pos, F_neg=F_neg, a_known_pheno_pos_in_S=a_known_pheno_pos_in_S,
        u_unknown_in_S=u_unknown_in_S, known_pheno_pos_in_F=known_pheno_pos_in_F,
        known_pheno_neg_in_F=known_pheno_neg_in_F, restrict_to_defined_denominators=True,
    )
    a, u = a_known_pheno_pos_in_S, u_unknown_in_S
    b = S_pos - u - a
    c, d = known_pheno_pos_in_F, known_pheno_neg_in_F
    m = F_neg - c - d
    params = {"S_pos": S_pos, "F_neg": F_neg, "observed_pheno_pos_in_S": a,
              "observed_pheno_neg_in_S": b, "unmeasured_in_S": u,
              "known_pheno_pos_in_F": c, "known_pheno_neg_in_F": d,
              "unmeasured_in_F": m, "reference_observed_S_prevalence_rational":
              _rational(Fraction(a, a + b)) if a + b > 0 else None}
    model = "unmeasured_F_vs_observed_S_phenotype_odds_shift"
    if not base.feasible or not base.defined:
        return _summarize([], g_value, operator_context="Operator_D2",
                          sensitivity_model=model, model_parameters=params, note=base.reason)
    if a + b == 0 and m > 0:
        return _unanchored(
            operator_context="Operator_D2", gamma=g_value, unrestricted_hull=base.contrast_hull,
            sensitivity_model=model, model_parameters=params,
            conditional=base.conditional_on_defined_denominators,
            note="No observed phenotype in outcome-positive S: finite Gamma is not evaluable "
                 "without an external reference distribution. Gamma=inf remains assumption-free.",
        )
    total = S_pos + F_neg
    points: list[_Point] = []
    for k in range(m + 1):
        f = c + k
        required = Fraction(1) if m == 0 else _required_gamma(k * b, (m - k) * a)
        # At fixed f the contrast is monotone in h. Restrict endpoints to the
        # defined phenotype denominators; this is exact, not a grid approximation.
        h_low = max(a, 1 - f)
        h_high = min(a + u, total - f - 1)
        if h_low > h_high:
            continue
        for h in sorted({h_low, h_high}):
            value = Fraction(h, h + f) - Fraction(S_pos - h, total - h - f)
            points.append(_Point(value, required, {
                "h_pheno_pos_in_S": h, "f_pheno_pos_in_F": f,
                "unknown_pheno_pos_in_S": h - a, "unknown_pheno_pos_in_F": k,
                "known_pheno_pos_in_F": c, "known_pheno_neg_in_F": d,
                "pheno_pos_total": h + f, "pheno_neg_total": total - h - f,
            }))
    return _summarize(
        points, g_value, operator_context="Operator_D2", sensitivity_model=model,
        model_parameters=params, reference_from_minimum_hull=True,
        conditional=base.conditional_on_defined_denominators,
        note="Gamma concerns phenotype odds in unmeasured F relative to observed S, not the effect "
             "odds ratio. Unknown S is unrestricted. Gamma-star is relative to the minimum-feasible "
             "Gamma hull and is not a positive-claim collapse rate. Zero reference cells can make "
             "the unrestricted endpoint discontinuous from all finite Gamma values.",
    )
