"""Operator B: Closed-form extremes, DP allocation counting, and G(q) recovery profiles."""

from __future__ import annotations

from dataclasses import dataclass
from fractions import Fraction
from typing import Any, Sequence

from .types import (
    IntervalHull,
    ensure_strict_nonneg_int,
    format_fraction_pp,
    fraction_to_dict,
)


@dataclass(frozen=True)
class GroupB:
    """Group input record for Operator B (allocation of unlinked known failures)."""

    group_id: str
    l_linked: int
    y_success: int
    c_unlinked_capacity: int
    fixed_u: int | None = None

    def __post_init__(self) -> None:
        if not self.group_id or not isinstance(self.group_id, str):
            raise ValueError("group_id must be a non-empty string")
        ensure_strict_nonneg_int(self.l_linked, f"{self.group_id}.l_linked")
        ensure_strict_nonneg_int(self.y_success, f"{self.group_id}.y_success")
        ensure_strict_nonneg_int(
            self.c_unlinked_capacity, f"{self.group_id}.c_unlinked_capacity"
        )
        if self.fixed_u is not None:
            ensure_strict_nonneg_int(self.fixed_u, f"{self.group_id}.fixed_u")


@dataclass(frozen=True)
class SubtotalRecoveryPoint:
    """Conditional contrast interval and deterministic width reduction G(q) = W - W(q)."""

    group_id: str
    subtotal_q: int
    n_allocations: int
    hull: IntervalHull
    original_width_prop: Fraction
    residual_width_prop: Fraction
    width_reduction_G_prop: Fraction

    def to_dict(self, *, digits: int = 2) -> dict[str, Any]:
        return {
            "group_id": self.group_id,
            "subtotal_q": self.subtotal_q,
            "n_allocations": self.n_allocations,
            "hull": self.hull.to_dict(digits=digits),
            "residual_width_pp_rounded": format_fraction_pp(
                self.residual_width_prop, digits=digits, signed=False
            ),
            "width_reduction_G_pp_rounded": format_fraction_pp(
                self.width_reduction_G_prop, digits=digits, signed=False
            ),
            "residual_width_pp_rational": f"{(self.residual_width_prop * 100).numerator}/{(self.residual_width_prop * 100).denominator}",
            "width_reduction_G_pp_rational": f"{(self.width_reduction_G_prop * 100).numerator}/{(self.width_reduction_G_prop * 100).denominator}",
        }


@dataclass(frozen=True)
class OperatorBResult:
    """Exact rational result for Operator B."""

    feasible: bool
    defined: bool
    conditional_on_defined_denominators: bool
    reason: str
    H_unlinked_known_failures: int
    focal_group_1: str
    focal_group_0: str
    n_feasible_allocations: int
    n_defined_allocations: int
    undefined_configurations: list[dict[str, Any]]
    exact_zero_attainable: bool | None
    contrast_hull: IntervalHull | None

    def to_dict(self, *, digits: int = 2) -> dict[str, Any]:
        return {
            "operator": "B",
            "feasible": self.feasible,
            "defined": self.defined,
            "conditional_on_defined_denominators": self.conditional_on_defined_denominators,
            "reason": self.reason,
            "H_unlinked_known_failures": self.H_unlinked_known_failures,
            "focal_group_1": self.focal_group_1,
            "focal_group_0": self.focal_group_0,
            "n_feasible_allocations": self.n_feasible_allocations,
            "n_defined_allocations": self.n_defined_allocations,
            "undefined_configurations": self.undefined_configurations,
            "exact_zero_attainable": self.exact_zero_attainable,
            "contrast_hull": self.contrast_hull.to_dict(digits=digits)
            if self.contrast_hull
            else None,
        }


def count_allocations_dp(capacities: Sequence[int], total_h: int) -> int:
    """Count integer vectors 0 <= u_i <= capacities[i] with sum(u_i) == total_h in O(G * H)."""
    if total_h < 0:
        return 0
    if not capacities:
        return 1 if total_h == 0 else 0
    if sum(capacities) < total_h:
        return 0
    dp = [0] * (total_h + 1)
    dp[0] = 1
    for cap in capacities:
        if cap < 0:
            return 0
        # Prefix-sum sliding window O(H) transition per group
        prefix = [0] * (total_h + 2)
        for s in range(total_h + 1):
            prefix[s + 1] = prefix[s] + dp[s]
        new_dp = [0] * (total_h + 1)
        for s in range(total_h + 1):
            lo = max(0, s - cap)
            new_dp[s] = prefix[s + 1] - prefix[lo]
        dp = new_dp
    return dp[total_h]


def _fill_other_capacities(
    other_groups: Sequence[GroupB], target_sum: int
) -> dict[str, int]:
    """Greedily construct a valid integer completion for non-focal groups summing to target_sum."""
    rem = target_sum
    out: dict[str, int] = {}
    for g in other_groups:
        if g.fixed_u is not None:
            out[g.group_id] = g.fixed_u
            rem -= g.fixed_u
    for g in other_groups:
        if g.fixed_u is None:
            take = min(g.c_unlinked_capacity, rem)
            out[g.group_id] = take
            rem -= take
    if rem != 0:
        raise AssertionError(f"Failed to construct other-group witness: remainder={rem}")
    return out


def enumerate_operator_b_allocations(
    groups: Sequence[GroupB], H: int
) -> list[dict[str, int]]:
    """Exhaustively enumerate all feasible allocations (used for small-set verification)."""
    results: list[dict[str, int]] = []
    n = len(groups)
    suffix_caps = [0] * (n + 1)
    for i in range(n - 1, -1, -1):
        g = groups[i]
        cap_hi = g.fixed_u if g.fixed_u is not None else g.c_unlinked_capacity
        suffix_caps[i] = suffix_caps[i + 1] + cap_hi

    current: dict[str, int] = {}

    def backtrack(idx: int, rem: int) -> None:
        if rem < 0 or rem > suffix_caps[idx]:
            return
        if idx == n:
            if rem == 0:
                results.append(dict(current))
            return
        g = groups[idx]
        if g.fixed_u is not None:
            if g.fixed_u <= g.c_unlinked_capacity:
                current[g.group_id] = g.fixed_u
                backtrack(idx + 1, rem - g.fixed_u)
            return
        lo = max(0, rem - suffix_caps[idx + 1])
        hi = min(g.c_unlinked_capacity, rem)
        for val in range(lo, hi + 1):
            current[g.group_id] = val
            backtrack(idx + 1, rem - val)

    backtrack(0, H)
    return results


def solve_operator_b(
    groups: Sequence[GroupB],
    H: int,
    *,
    focal_group_1: str = "1",
    focal_group_0: str = "0",
    restrict_to_defined_denominators: bool = False,
    enumerate_if_at_most: int = 5000,
) -> OperatorBResult:
    """Solve Operator B using exact O(1) closed-form analytical extremes.

    For contrast Delta_B(u) = 100 * (y_1 / (l_1 + u_1) - y_0 / (l_0 + u_0)):
    Because y_1 >= 0 and y_0 >= 0, Delta_B is monotonically non-increasing in u_1
    and monotonically non-decreasing in u_0. On the projected feasible polytope
      lo_1 <= u_1 <= hi_1,  lo_0 <= u_0 <= hi_0,  H_rem - C_other <= u_1 + u_0 <= H_rem,
    the component-wise dominant corner (u_1^*, u_0^*) = (min(hi_1, H_rem - lo_0),
    max(lo_0, H_rem - C_other - u_1^*)) simultaneously maximizes u_1 and minimizes u_0
    among ALL feasible points, achieving the exact global minimum in O(1) operations.
    Symmetrically, (u_1^**, u_0^**) achieves the exact global maximum in O(1) operations.
    """
    ensure_strict_nonneg_int(H, "H")
    if len(groups) < 2:
        raise ValueError("Operator B requires at least two groups")

    by_id: dict[str, GroupB] = {}
    for g in groups:
        if g.group_id in by_id:
            raise ValueError(f"Duplicate group_id: {g.group_id!r}")
        by_id[g.group_id] = g

    if focal_group_1 not in by_id or focal_group_0 not in by_id:
        raise ValueError(
            f"Designated focal groups ({focal_group_1!r}, {focal_group_0!r}) not found in groups"
        )
    if focal_group_1 == focal_group_0:
        raise ValueError("focal_group_1 and focal_group_0 must be distinct")

    for g in groups:
        if g.y_success > g.l_linked:
            return OperatorBResult(
                feasible=False,
                defined=False,
                conditional_on_defined_denominators=False,
                reason=f"Group {g.group_id}: y_success ({g.y_success}) > l_linked ({g.l_linked})",
                H_unlinked_known_failures=H,
                focal_group_1=focal_group_1,
                focal_group_0=focal_group_0,
                n_feasible_allocations=0,
                n_defined_allocations=0,
                undefined_configurations=[],
                exact_zero_attainable=None,
                contrast_hull=None,
            )
        if g.fixed_u is not None and g.fixed_u > g.c_unlinked_capacity:
            return OperatorBResult(
                feasible=False,
                defined=False,
                conditional_on_defined_denominators=False,
                reason=(
                    f"Group {g.group_id}: fixed_u ({g.fixed_u}) exceeds capacity "
                    f"({g.c_unlinked_capacity})"
                ),
                H_unlinked_known_failures=H,
                focal_group_1=focal_group_1,
                focal_group_0=focal_group_0,
                n_feasible_allocations=0,
                n_defined_allocations=0,
                undefined_configurations=[],
                exact_zero_attainable=None,
                contrast_hull=None,
            )

    fixed_sum = sum(g.fixed_u for g in groups if g.fixed_u is not None)
    free_caps = [g.c_unlinked_capacity for g in groups if g.fixed_u is None]
    n_feasible = count_allocations_dp(free_caps, H - fixed_sum)

    if n_feasible == 0:
        return OperatorBResult(
            feasible=False,
            defined=False,
            conditional_on_defined_denominators=False,
            reason=f"No feasible integer allocation of H={H} within capacities and fixed subtotals",
            H_unlinked_known_failures=H,
            focal_group_1=focal_group_1,
            focal_group_0=focal_group_0,
            n_feasible_allocations=0,
            n_defined_allocations=0,
            undefined_configurations=[],
            exact_zero_attainable=None,
            contrast_hull=None,
        )

    g1 = by_id[focal_group_1]
    g0 = by_id[focal_group_0]
    other_groups = [
        g for g in groups if g.group_id not in (focal_group_1, focal_group_0)
    ]
    other_fixed = sum(g.fixed_u for g in other_groups if g.fixed_u is not None)
    other_free_caps = [g.c_unlinked_capacity for g in other_groups if g.fixed_u is None]
    C_other = sum(other_free_caps)
    H_rem = H - other_fixed  # total assigned to u_1 + u_0 + sum(other_free)

    lo1 = g1.fixed_u if g1.fixed_u is not None else 0
    hi1 = g1.fixed_u if g1.fixed_u is not None else g1.c_unlinked_capacity
    lo0 = g0.fixed_u if g0.fixed_u is not None else 0
    hi0 = g0.fixed_u if g0.fixed_u is not None else g0.c_unlinked_capacity

    # Check whether zero denominators (l_1 + u_1 == 0 or l_0 + u_0 == 0) can occur
    undefined_configs: list[dict[str, Any]] = []
    n_undef = 0
    if g1.l_linked == 0 and lo1 == 0:
        # Count allocations with u_1 == 0
        rem_u1_zero = H_rem - 0
        caps_for_u1_zero = ([0] if g0.fixed_u is not None else [g0.c_unlinked_capacity]) + other_free_caps
        target_u1_zero = rem_u1_zero - (g0.fixed_u if g0.fixed_u is not None else 0)
        cnt_u1_zero = count_allocations_dp(caps_for_u1_zero, target_u1_zero)
        if cnt_u1_zero > 0:
            undefined_configs.append(
                {
                    "group_id": focal_group_1,
                    "condition": f"l_1=0 and u_1=0",
                    "count": cnt_u1_zero,
                }
            )
            n_undef += cnt_u1_zero
    if g0.l_linked == 0 and lo0 == 0:
        rem_u0_zero = H_rem - 0
        caps_for_u0_zero = ([0] if g1.fixed_u is not None else [g1.c_unlinked_capacity]) + other_free_caps
        target_u0_zero = rem_u0_zero - (g1.fixed_u if g1.fixed_u is not None else 0)
        cnt_u0_zero = count_allocations_dp(caps_for_u0_zero, target_u0_zero)
        if cnt_u0_zero > 0:
            undefined_configs.append(
                {
                    "group_id": focal_group_0,
                    "condition": f"l_0=0 and u_0=0",
                    "count": cnt_u0_zero,
                }
            )
            # Subtract overlap where BOTH u_1=0 and u_0=0
            overlap = 0
            if g1.l_linked == 0 and lo1 == 0:
                overlap = count_allocations_dp(other_free_caps, H_rem)
            n_undef += cnt_u0_zero - overlap

    n_defined = n_feasible - n_undef

    if undefined_configs and not restrict_to_defined_denominators:
        return OperatorBResult(
            feasible=True,
            defined=False,
            conditional_on_defined_denominators=False,
            reason=(
                "Zero denominator attainable in feasible set; pass "
                "restrict_to_defined_denominators=True for subdomain bounds"
            ),
            H_unlinked_known_failures=H,
            focal_group_1=focal_group_1,
            focal_group_0=focal_group_0,
            n_feasible_allocations=n_feasible,
            n_defined_allocations=n_defined,
            undefined_configurations=undefined_configs,
            exact_zero_attainable=None,
            contrast_hull=None,
        )

    if n_defined == 0:
        return OperatorBResult(
            feasible=True,
            defined=False,
            conditional_on_defined_denominators=restrict_to_defined_denominators,
            reason="All feasible allocations produce a zero denominator",
            H_unlinked_known_failures=H,
            focal_group_1=focal_group_1,
            focal_group_0=focal_group_0,
            n_feasible_allocations=n_feasible,
            n_defined_allocations=0,
            undefined_configurations=undefined_configs,
            exact_zero_attainable=None,
            contrast_hull=None,
        )

    dom_lo1 = max(lo1, 1 if g1.l_linked == 0 else 0)
    dom_lo0 = max(lo0, 1 if g0.l_linked == 0 else 0)

    # Closed-form minimum: maximize u_1 in [dom_lo1, hi1], minimize u_0 in [dom_lo0, hi0]
    # subject to H_rem - C_other <= u_1 + u_0 <= H_rem.
    u1_min_w = min(hi1, H_rem - dom_lo0)
    u0_min_w = max(dom_lo0, H_rem - C_other - u1_min_w)

    # Closed-form maximum: maximize u_0 in [dom_lo0, hi0], minimize u_1 in [dom_lo1, hi1]
    u0_max_w = min(hi0, H_rem - dom_lo1)
    u1_max_w = max(dom_lo1, H_rem - C_other - u0_max_w)

    # Construct full G-group witnesses
    other_at_min = _fill_other_capacities(other_groups, H - u1_min_w - u0_min_w)
    alloc_min = {focal_group_1: u1_min_w, focal_group_0: u0_min_w, **other_at_min}

    other_at_max = _fill_other_capacities(other_groups, H - u1_max_w - u0_max_w)
    alloc_max = {focal_group_1: u1_max_w, focal_group_0: u0_max_w, **other_at_max}

    lower_prop = Fraction(g1.y_success, g1.l_linked + u1_min_w) - Fraction(
        g0.y_success, g0.l_linked + u0_min_w
    )
    upper_prop = Fraction(g1.y_success, g1.l_linked + u1_max_w) - Fraction(
        g0.y_success, g0.l_linked + u0_max_w
    )

    exact_zero: bool | None = None
    if n_feasible <= enumerate_if_at_most:
        all_allocs = enumerate_operator_b_allocations(groups, H)
        exact_zero = False
        for a in all_allocs:
            d1 = g1.l_linked + a[focal_group_1]
            d0 = g0.l_linked + a[focal_group_0]
            if d1 > 0 and d0 > 0:
                val = Fraction(g1.y_success, d1) - Fraction(g0.y_success, d0)
                if val == 0:
                    exact_zero = True
                    break
    else:
        # Check whether y_1 * (l_0 + u_0) == y_0 * (l_1 + u_1) has an integer solution in polytope
        if g1.y_success == 0 and g0.y_success == 0:
            exact_zero = True
        elif g1.y_success == 0 or g0.y_success == 0:
            exact_zero = False
        else:
            from math import gcd

            g_div = gcd(g1.y_success, g0.y_success)
            step1 = g1.y_success // g_div  # (l_1 + u_1) must be k * step1
            step0 = g0.y_success // g_div  # (l_0 + u_0) must be k * step0
            # Wait: y_1 / (l_1 + u_1) == y_0 / (l_0 + u_0) <=> (l_1 + u_1)/y_1 == (l_0 + u_0)/y_0
            # Let (l_1 + u_1) = k * (y_1 // g_div) and (l_0 + u_0) = k * (y_0 // g_div)
            k_lo = max(
                (g1.l_linked + dom_lo1 + step1 - 1) // step1,
                (g0.l_linked + dom_lo0 + step0 - 1) // step0,
            )
            k_hi = min(
                (g1.l_linked + hi1) // step1,
                (g0.l_linked + hi0) // step0,
            )
            exact_zero = False
            for k in range(k_lo, k_hi + 1):
                cand_u1 = k * step1 - g1.l_linked
                cand_u0 = k * step0 - g0.l_linked
                if H_rem - C_other <= cand_u1 + cand_u0 <= H_rem:
                    exact_zero = True
                    break

    hull = IntervalHull(
        lower_prop=lower_prop,
        upper_prop=upper_prop,
        witness_min={
            "allocation_id": f"B_min_u1={u1_min_w}_u0={u0_min_w}",
            "u": alloc_min,
            "denominators": {
                focal_group_1: g1.l_linked + u1_min_w,
                focal_group_0: g0.l_linked + u0_min_w,
            },
        },
        witness_max={
            "allocation_id": f"B_max_u1={u1_max_w}_u0={u0_max_w}",
            "u": alloc_max,
            "denominators": {
                focal_group_1: g1.l_linked + u1_max_w,
                focal_group_0: g0.l_linked + u0_max_w,
            },
        },
    )

    reason = (
        "Closed-form exact bounds on positive-denominator subdomain"
        if undefined_configs
        else "Closed-form exact rational bounds computed"
    )
    return OperatorBResult(
        feasible=True,
        defined=True,
        conditional_on_defined_denominators=bool(undefined_configs),
        reason=reason,
        H_unlinked_known_failures=H,
        focal_group_1=focal_group_1,
        focal_group_0=focal_group_0,
        n_feasible_allocations=n_feasible,
        n_defined_allocations=n_defined,
        undefined_configurations=undefined_configs,
        exact_zero_attainable=exact_zero,
        contrast_hull=hull,
    )


def compute_subtotal_recovery_profile(
    groups: Sequence[GroupB],
    H: int,
    *,
    recover_group_id: str = "1",
    focal_group_1: str = "1",
    focal_group_0: str = "0",
    digits: int = 2,
) -> dict[str, Any]:
    """Compute conditional intervals F_B(q) = {u in F_B : u_{recover_group} = q} and G(q)."""
    base = solve_operator_b(
        groups, H, focal_group_1=focal_group_1, focal_group_0=focal_group_0
    )
    if not base.feasible or not base.defined or base.contrast_hull is None:
        raise ValueError(f"Base Operator B problem not defined: {base.reason}")

    W_orig = base.contrast_hull.width_prop
    target_g = next(g for g in groups if g.group_id == recover_group_id)
    q_lo = target_g.fixed_u if target_g.fixed_u is not None else 0
    q_hi = (
        target_g.fixed_u
        if target_g.fixed_u is not None
        else min(target_g.c_unlinked_capacity, H)
    )

    points: list[SubtotalRecoveryPoint] = []
    for q in range(q_lo, q_hi + 1):
        mod_groups = [
            GroupB(
                group_id=g.group_id,
                l_linked=g.l_linked,
                y_success=g.y_success,
                c_unlinked_capacity=g.c_unlinked_capacity,
                fixed_u=q if g.group_id == recover_group_id else g.fixed_u,
            )
            for g in groups
        ]
        res_q = solve_operator_b(
            mod_groups,
            H,
            focal_group_1=focal_group_1,
            focal_group_0=focal_group_0,
        )
        if res_q.feasible and res_q.defined and res_q.contrast_hull is not None:
            W_q = res_q.contrast_hull.width_prop
            G_q = W_orig - W_q
            if G_q < 0:
                raise AssertionError("Monotonicity violated: subset widened interval")
            points.append(
                SubtotalRecoveryPoint(
                    group_id=recover_group_id,
                    subtotal_q=q,
                    n_allocations=res_q.n_feasible_allocations,
                    hull=res_q.contrast_hull,
                    original_width_prop=W_orig,
                    residual_width_prop=W_q,
                    width_reduction_G_prop=G_q,
                )
            )

    max_res_width = max((p.residual_width_prop for p in points), default=Fraction(0))
    min_G = min((p.width_reduction_G_prop for p in points), default=Fraction(0))

    return {
        "recover_group_id": recover_group_id,
        "original_width": fraction_to_dict(W_orig, digits=digits, signed_pp=False),
        "max_residual_width": fraction_to_dict(
            max_res_width, digits=digits, signed_pp=False
        ),
        "guaranteed_min_width_reduction_G": fraction_to_dict(
            min_G, digits=digits, signed_pp=False
        ),
        "total_allocations_sum": sum(p.n_allocations for p in points),
        "points": [p.to_dict(digits=digits) for p in points],
    }
