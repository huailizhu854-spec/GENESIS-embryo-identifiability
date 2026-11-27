"""Operator D: Failure-label masking thresholds (D1) and missing-phenotype bounds (D2)."""

from __future__ import annotations

from dataclasses import dataclass
from fractions import Fraction
from math import gcd
from typing import Any

from .types import (
    IntervalHull,
    ensure_strict_nonneg_int,
    format_fraction_pp,
    fraction_to_dict,
)


@dataclass(frozen=True)
class OperatorD1Result:
    """Exact rational result for Operator D1 (failure-label masking stress test)."""

    feasible: bool
    strictly_positive_full_benchmark: bool
    reason: str
    n1: int
    y1: int
    f1: int
    n0: int
    y0: int
    f0: int
    full_contrast_prop: Fraction | None
    enumerated_mask_patterns: int
    defined_mask_patterns: int
    kappa_id: int | None
    kappa_id_witness: dict[str, Any] | None
    kappa_link: int | None
    kappa_link_witness: dict[str, Any] | None

    def to_dict(self, *, digits: int = 2) -> dict[str, Any]:
        def threshold_status(value):
            if not self.feasible:
                return 'undefined_invalid_inputs'
            if not self.strictly_positive_full_benchmark:
                return 'not_applicable_nonpositive_full_contrast'
            return 'attained' if value is not None else 'unattained'
        return {
            "operator": "D1",
            "feasible": self.feasible,
            "strictly_positive_full_benchmark": self.strictly_positive_full_benchmark,
            "reason": self.reason,
            "group1": {"n_total": self.n1, "y_success": self.y1, "f_failure": self.f1},
            "group0": {"n_total": self.n0, "y_success": self.y0, "f_failure": self.f0},
            "full_contrast": fraction_to_dict(self.full_contrast_prop, digits=digits)
            if self.full_contrast_prop is not None
            else None,
            "enumerated_mask_patterns": self.enumerated_mask_patterns,
            "defined_mask_patterns": self.defined_mask_patterns,
            "kappa_id": self.kappa_id,
            "kappa_id_status": threshold_status(self.kappa_id),
            "kappa_id_witness": self.kappa_id_witness,
            "kappa_link": self.kappa_link,
            "kappa_link_status": threshold_status(self.kappa_link),
            "kappa_link_witness": self.kappa_link_witness,
        }


def _exact_zero_in_d1_auditor_set(
    y1: int, l1: int, y0: int, l0: int, H: int
) -> bool:
    """Check if there exists integer (t1, t0) >= 0 with t1 + t0 = H and y1/(l1+t1) == y0/(l0+t0)."""
    if y1 == 0 and y0 == 0:
        return True
    if y1 == 0 or y0 == 0:
        return False
    # y1 * (l0 + H - t1) == y0 * (l1 + t1)
    # <=> y1 * (l0 + H) - y0 * l1 == (y1 + y0) * t1
    lhs = y1 * (l0 + H) - y0 * l1
    denom = y1 + y0
    if lhs < 0 or lhs % denom != 0:
        return False
    t1 = lhs // denom
    return 0 <= t1 <= H


def solve_operator_d1(
    *,
    n1: int,
    y1: int,
    n0: int,
    y0: int,
    verify_by_enumeration_up_to: int = 5000,
    digits: int = 2,
) -> OperatorD1Result:
    """Compute exact closed-form failure-label masking thresholds kappa_id and kappa_link.

    Given complete benchmark arms (n_1, y_1) and (n_0, y_0) with f_g = n_g - y_g:
    A generator hides m_g in [0, f_g] failures (H = m_1 + m_0) and supplies only
    (y_1, y_0, l_1 = n_1 - m_1, l_0 = n_0 - m_0, H) to the auditor, where l_1 > 0, l_0 > 0.
    For fixed (m_1, m_0), the auditor's worst-case reallocation assigns (t_1 = H, t_0 = 0):
      min_{t in F_{D1}(m)} Delta_{D1}(t; m) = 100 * [ y_1 / (n_1 + m_0) - y_0 / (n_0 - m_0) ].
    Conditional on y_1 / n_1 > y_0 / n_0:
      - kappa_id = min_{m} { m_1 + m_0 : y_1*(n_0 - m_0) <= y_0*(n_1 + m_0) }
        Attained uniquely in minimum H at m_1 = 0, m_0 = ceil((y_1*n_0 - y_0*n_1) / (y_1 + y_0))
        whenever y_0 > 0 (unattained if y_0 == 0).
      - kappa_link = min_{m} { m_1 + m_0 : y_1 / (n_1 - m_1) < y_0 / (n_0 - m_0) }
        Attained in minimum H at m_1 = 0, m_0 = floor((y_1*n_0 - y_0*n_1) / y_1) + 1
        whenever that m_0 <= f_0 and n_0 - m_0 > 0 (unattained if y_0 == 0 or y_1 == n_1).
    """
    ensure_strict_nonneg_int(n1, "n1")
    ensure_strict_nonneg_int(y1, "y1")
    ensure_strict_nonneg_int(n0, "n0")
    ensure_strict_nonneg_int(y0, "y0")

    if n1 == 0 or n0 == 0 or y1 > n1 or y0 > n0:
        return OperatorD1Result(
            feasible=False,
            strictly_positive_full_benchmark=False,
            reason=f"Invalid arm counts: (y1={y1}, n1={n1}), (y0={y0}, n0={n0})",
            n1=n1,
            y1=y1,
            f1=max(0, n1 - y1),
            n0=n0,
            y0=y0,
            f0=max(0, n0 - y0),
            full_contrast_prop=None,
            enumerated_mask_patterns=0,
            defined_mask_patterns=0,
            kappa_id=None,
            kappa_id_witness=None,
            kappa_link=None,
            kappa_link_witness=None,
        )

    f1 = n1 - y1
    f0 = n0 - y0
    enum_patterns = (f1 + 1) * (f0 + 1)
    max_m1_def = f1 - (1 if y1 == 0 else 0)
    max_m0_def = f0 - (1 if y0 == 0 else 0)
    defined_patterns = (max_m1_def + 1) * (max_m0_def + 1)

    full_contrast = Fraction(y1, n1) - Fraction(y0, n0)
    if full_contrast <= 0:
        return OperatorD1Result(
            feasible=True,
            strictly_positive_full_benchmark=False,
            reason=(
                "Full-benchmark contrast is not strictly positive; "
                "kappa_id and kappa_link require y1/n1 > y0/n0"
            ),
            n1=n1,
            y1=y1,
            f1=f1,
            n0=n0,
            y0=y0,
            f0=f0,
            full_contrast_prop=full_contrast,
            enumerated_mask_patterns=enum_patterns,
            defined_mask_patterns=defined_patterns,
            kappa_id=None,
            kappa_id_witness=None,
            kappa_link=None,
            kappa_link_witness=None,
        )

    cross_diff = y1 * n0 - y0 * n1  # > 0 since full_contrast > 0

    # 1. Exact closed-form kappa_id
    kappa_id: int | None = None
    kappa_id_witness: dict[str, Any] | None = None
    if y0 > 0:
        denom_id = y1 + y0
        m0_id = (cross_diff + denom_id - 1) // denom_id  # exact ceil(cross_diff / (y1 + y0))
        if m0_id <= max_m0_def:
            kappa_id = m0_id
            l1_id = n1
            l0_id = n0 - m0_id
            min_prop = Fraction(y1, l1_id + kappa_id) - Fraction(y0, l0_id)
            max_prop = Fraction(y1, l1_id) - Fraction(y0, l0_id + kappa_id)
            kappa_id_witness = {
                "generator_mask_m": {"m1": 0, "m0": m0_id, "H": kappa_id},
                "auditor_inputs": {
                    "y1": y1,
                    "l1": l1_id,
                    "y0": y0,
                    "l0": l0_id,
                    "H": kappa_id,
                },
                "adversarial_reallocation_t": {"t1": kappa_id, "t0": 0},
                "auditor_hull_pp_rounded": [
                    format_fraction_pp(min_prop, digits=digits),
                    format_fraction_pp(max_prop, digits=digits),
                ],
                "auditor_min_contrast": fraction_to_dict(min_prop, digits=digits),
                "auditor_max_contrast": fraction_to_dict(max_prop, digits=digits),
                "exact_zero_completion_attainable": _exact_zero_in_d1_auditor_set(
                    y1, l1_id, y0, l0_id, kappa_id
                ),
            }

    # 2. Exact closed-form kappa_link
    kappa_link: int | None = None
    kappa_link_witness: dict[str, Any] | None = None
    if y0 > 0 and y1 < n1:
        # Need y1 * (n0 - m0) < y0 * n1 <=> cross_diff < y1 * m0 <=> m0 >= floor(cross_diff / y1) + 1
        m0_link = (cross_diff // y1) + 1
        if m0_link <= max_m0_def:
            kappa_link = m0_link
            l1_lk = n1
            l0_lk = n0 - m0_link
            linked_contrast = Fraction(y1, l1_lk) - Fraction(y0, l0_lk)
            kappa_link_witness = {
                "generator_mask_m": {"m1": 0, "m0": m0_link, "H": kappa_link},
                "auditor_inputs": {
                    "y1": y1,
                    "l1": l1_lk,
                    "y0": y0,
                    "l0": l0_lk,
                    "H": kappa_link,
                },
                "linked_only_contrast": fraction_to_dict(linked_contrast, digits=digits),
            }

    # Optional self-verification against exhaustive mask enumeration on small benchmarks
    if enum_patterns <= verify_by_enumeration_up_to:
        enum_id: int | None = None
        enum_link: int | None = None
        for m1 in range(max_m1_def + 1):
            l1 = n1 - m1
            for m0 in range(max_m0_def + 1):
                l0 = n0 - m0
                H = m1 + m0
                worst_delta = Fraction(y1, l1 + H) - Fraction(y0, l0)
                if worst_delta <= 0 and (enum_id is None or H < enum_id):
                    enum_id = H
                linked_delta = Fraction(y1, l1) - Fraction(y0, l0)
                if linked_delta < 0 and (enum_link is None or H < enum_link):
                    enum_link = H
        if enum_id != kappa_id or enum_link != kappa_link:
            raise AssertionError(
                f"Closed-form vs enumeration mismatch: ({kappa_id}, {kappa_link}) != ({enum_id}, {enum_link})"
            )

    return OperatorD1Result(
        feasible=True,
        strictly_positive_full_benchmark=True,
        reason="Exact closed-form D1 masking thresholds computed",
        n1=n1,
        y1=y1,
        f1=f1,
        n0=n0,
        y0=y0,
        f0=f0,
        full_contrast_prop=full_contrast,
        enumerated_mask_patterns=enum_patterns,
        defined_mask_patterns=defined_patterns,
        kappa_id=kappa_id,
        kappa_id_witness=kappa_id_witness,
        kappa_link=kappa_link,
        kappa_link_witness=kappa_link_witness,
    )


@dataclass(frozen=True)
class OperatorD2Result:
    """Exact rational result for Operator D2 (missing phenotypes across outcome groups)."""

    feasible: bool
    defined: bool
    conditional_on_defined_denominators: bool
    reason: str
    S_pos: int
    F_neg: int
    a_known_pheno_pos_in_S: int
    u_unknown_in_S: int
    f_bounds_in_F: tuple[int, int]
    h_bounds_in_S: tuple[int, int]
    n_feasible_pairs: int
    n_defined_pairs: int
    undefined_configurations: list[dict[str, int]]
    contrast_hull: IntervalHull | None

    def to_dict(self, *, digits: int = 2) -> dict[str, Any]:
        return {
            "operator": "D2",
            "feasible": self.feasible,
            "defined": self.defined,
            "conditional_on_defined_denominators": self.conditional_on_defined_denominators,
            "reason": self.reason,
            "S_pos": self.S_pos,
            "F_neg": self.F_neg,
            "a_known_pheno_pos_in_S": self.a_known_pheno_pos_in_S,
            "u_unknown_in_S": self.u_unknown_in_S,
            "h_bounds_in_S": list(self.h_bounds_in_S),
            "f_bounds_in_F": list(self.f_bounds_in_F),
            "n_feasible_pairs": self.n_feasible_pairs,
            "n_defined_pairs": self.n_defined_pairs,
            "undefined_configurations": self.undefined_configurations,
            "contrast_hull": self.contrast_hull.to_dict(digits=digits)
            if self.contrast_hull
            else None,
        }


def solve_operator_d2(
    *,
    S_pos: int,
    F_neg: int,
    a_known_pheno_pos_in_S: int,
    u_unknown_in_S: int,
    known_pheno_pos_in_F: int = 0,
    known_pheno_neg_in_F: int = 0,
    restrict_to_defined_denominators: bool = False,
) -> OperatorD2Result:
    """Compute exact finite-cohort bounds for missing phenotypes across outcome groups.

    Feasible set:
      F_{D2} = { (h, f) in Z^2 : a <= h <= a + u,  c_F <= f <= F - d_F }
    Contrast (outcome-positive proportion in phenotype-positive minus phenotype-negative):
      Delta_{D2}(h, f) = 100 * [ h / (h + f) - (S - h) / (S + F - h - f) ].
    On the defined domain 0 < h + f < S + F, Delta_{D2}(h, f) is monotonically
    non-decreasing in h and monotonically non-increasing in f!
    """
    for name, val in (
        ("S_pos", S_pos),
        ("F_neg", F_neg),
        ("a_known_pheno_pos_in_S", a_known_pheno_pos_in_S),
        ("u_unknown_in_S", u_unknown_in_S),
        ("known_pheno_pos_in_F", known_pheno_pos_in_F),
        ("known_pheno_neg_in_F", known_pheno_neg_in_F),
    ):
        ensure_strict_nonneg_int(val, name)

    h_lo = a_known_pheno_pos_in_S
    h_hi = a_known_pheno_pos_in_S + u_unknown_in_S
    f_lo = known_pheno_pos_in_F
    f_hi = F_neg - known_pheno_neg_in_F

    if h_hi > S_pos or f_lo > f_hi or (S_pos + F_neg) == 0:
        return OperatorD2Result(
            feasible=False,
            defined=False,
            conditional_on_defined_denominators=False,
            reason="Incompatible phenotype count constraints in S or F",
            S_pos=S_pos,
            F_neg=F_neg,
            a_known_pheno_pos_in_S=a_known_pheno_pos_in_S,
            u_unknown_in_S=u_unknown_in_S,
            f_bounds_in_F=(f_lo, max(f_lo, f_hi)),
            h_bounds_in_S=(h_lo, h_hi),
            n_feasible_pairs=0,
            n_defined_pairs=0,
            undefined_configurations=[],
            contrast_hull=None,
        )

    n_total = S_pos + F_neg
    n_feasible = (h_hi - h_lo + 1) * (f_hi - f_lo + 1)
    undef_configs: list[dict[str, int]] = []
    if h_lo == 0 and f_lo == 0:
        undef_configs.append({"h": 0, "f": 0})
    if h_hi == S_pos and f_hi == F_neg:
        undef_configs.append({"h": S_pos, "f": F_neg})
    n_defined = n_feasible - len(undef_configs)

    if undef_configs and not restrict_to_defined_denominators:
        return OperatorD2Result(
            feasible=True,
            defined=False,
            conditional_on_defined_denominators=False,
            reason=(
                "Zero phenotype-group denominator attainable at boundary; pass "
                "restrict_to_defined_denominators=True for subdomain bounds"
            ),
            S_pos=S_pos,
            F_neg=F_neg,
            a_known_pheno_pos_in_S=a_known_pheno_pos_in_S,
            u_unknown_in_S=u_unknown_in_S,
            f_bounds_in_F=(f_lo, f_hi),
            h_bounds_in_S=(h_lo, h_hi),
            n_feasible_pairs=n_feasible,
            n_defined_pairs=n_defined,
            undefined_configurations=undef_configs,
            contrast_hull=None,
        )

    if n_defined <= 0:
        return OperatorD2Result(
            feasible=True,
            defined=False,
            conditional_on_defined_denominators=restrict_to_defined_denominators,
            reason="No defined configurations with both phenotype groups non-empty",
            S_pos=S_pos,
            F_neg=F_neg,
            a_known_pheno_pos_in_S=a_known_pheno_pos_in_S,
            u_unknown_in_S=u_unknown_in_S,
            f_bounds_in_F=(f_lo, f_hi),
            h_bounds_in_S=(h_lo, h_hi),
            n_feasible_pairs=n_feasible,
            n_defined_pairs=0,
            undefined_configurations=undef_configs,
            contrast_hull=None,
        )

    def eval_d2(h: int, f: int) -> Fraction:
        return Fraction(h, h + f) - Fraction(S_pos - h, n_total - h - f)

    # Candidate extreme corners on the defined subdomain:
    # Unconstrained min is at (h_lo, f_hi); if h_lo + f_hi == 0 or == n_total, check adjacent corners!
    min_candidates: list[tuple[int, int]] = []
    for hc, fc in [
        (h_lo, f_hi),
        (h_lo, f_hi - 1),
        (h_lo + 1, f_hi),
        (h_lo, f_lo),
        (h_lo + 1, f_lo),
        (h_lo, f_lo + 1),
    ]:
        if h_lo <= hc <= h_hi and f_lo <= fc <= f_hi and 0 < (hc + fc) < n_total:
            min_candidates.append((hc, fc))

    max_candidates: list[tuple[int, int]] = []
    for hc, fc in [
        (h_hi, f_lo),
        (h_hi, f_lo + 1),
        (h_hi - 1, f_lo),
        (h_hi, f_hi),
        (h_hi - 1, f_hi),
        (h_hi, f_hi - 1),
    ]:
        if h_lo <= hc <= h_hi and f_lo <= fc <= f_hi and 0 < (hc + fc) < n_total:
            max_candidates.append((hc, fc))

    h_min_w, f_min_w = min(min_candidates, key=lambda p: eval_d2(p[0], p[1]))
    h_max_w, f_max_w = max(max_candidates, key=lambda p: eval_d2(p[0], p[1]))

    lower_prop = eval_d2(h_min_w, f_min_w)
    upper_prop = eval_d2(h_max_w, f_max_w)

    hull = IntervalHull(
        lower_prop=lower_prop,
        upper_prop=upper_prop,
        witness_min={
            "h_pheno_pos_in_S": h_min_w,
            "f_pheno_pos_in_F": f_min_w,
            "pheno_pos_total": h_min_w + f_min_w,
            "pheno_neg_total": n_total - h_min_w - f_min_w,
        },
        witness_max={
            "h_pheno_pos_in_S": h_max_w,
            "f_pheno_pos_in_F": f_max_w,
            "pheno_pos_total": h_max_w + f_max_w,
            "pheno_neg_total": n_total - h_max_w - f_max_w,
        },
    )

    return OperatorD2Result(
        feasible=True,
        defined=True,
        conditional_on_defined_denominators=bool(undef_configs),
        reason=(
            "Exact rational D2 bounds on defined subdomain"
            if undef_configs
            else "Exact rational D2 bounds computed"
        ),
        S_pos=S_pos,
        F_neg=F_neg,
        a_known_pheno_pos_in_S=a_known_pheno_pos_in_S,
        u_unknown_in_S=u_unknown_in_S,
        f_bounds_in_F=(f_lo, f_hi),
        h_bounds_in_S=(h_lo, h_hi),
        n_feasible_pairs=n_feasible,
        n_defined_pairs=n_defined,
        undefined_configurations=undef_configs,
        contrast_hull=hull,
    )
