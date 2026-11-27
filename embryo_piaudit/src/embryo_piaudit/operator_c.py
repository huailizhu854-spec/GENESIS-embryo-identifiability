"""Operator C: exact Kitagawa DP, numerical MILP candidates, and reconciliation."""

from __future__ import annotations

from dataclasses import dataclass
from fractions import Fraction
from typing import Any, Literal, Sequence

import numpy as np
from scipy.optimize import LinearConstraint, milp
from scipy.sparse import csc_matrix

from .operator_b import GroupB, count_allocations_dp, solve_operator_b
from .types import (
    IntervalHull,
    ensure_strict_nonneg_int,
    format_fraction_pp,
    fraction_to_dict,
)


@dataclass(frozen=True)
class StratumC:
    """Period-by-stratum record for symmetric Kitagawa decomposition."""

    stratum_id: str
    l0: int
    y0: int
    c0: int
    l1: int
    y1: int
    c1: int

    def __post_init__(self) -> None:
        if not self.stratum_id or not isinstance(self.stratum_id, str):
            raise ValueError("stratum_id must be a non-empty string")
        for name, val in (
            ("l0", self.l0),
            ("y0", self.y0),
            ("c0", self.c0),
            ("l1", self.l1),
            ("y1", self.y1),
            ("c1", self.c1),
        ):
            ensure_strict_nonneg_int(val, f"{self.stratum_id}.{name}")
        if self.y0 > self.l0 or self.y1 > self.l1:
            raise ValueError(f"Stratum {self.stratum_id}: successes exceed linked count")


@dataclass(frozen=True)
class KitagawaScenario:
    """Single grading or classification scenario s in S for Operator C."""

    scenario_id: str
    strata: tuple[StratumC, ...]
    external_capacity: int = 0

    def __post_init__(self) -> None:
        if not isinstance(self.scenario_id, str) or not self.scenario_id:
            raise ValueError("scenario_id must be non-empty")
        if not self.strata:
            raise ValueError("KitagawaScenario requires at least one stratum")
        if len({s.stratum_id for s in self.strata}) != len(self.strata):
            raise ValueError("stratum_id must be unique within a scenario to preserve witness identity")
        ensure_strict_nonneg_int(self.external_capacity, "external_capacity")


@dataclass(frozen=True)
class KitagawaResult:
    """Kitagawa results with an explicit optimisation certification scope.

    DP/enumeration extrema are exact. MILP candidates have exact feasible witnesses,
    but the floating-point optimiser does not certify exact global optimality.
    """

    feasible: bool
    defined: bool
    conditional_on_defined_denominators: bool
    solver_method: str
    n_scenarios: int
    H_unlinked_known_failures: int
    total_allocations_across_scenarios: int
    total_defined_allocations: int
    linked_only: dict[str, Any] | None
    within_stratum_hull: IntervalHull | None
    composition_hull: IntervalHull | None
    total_contrast_hull: IntervalHull | None

    def to_dict(self, *, digits: int = 2) -> dict[str, Any]:
        return {
            "operator": "C_kitagawa",
            "feasible": self.feasible,
            "defined": self.defined,
            "conditional_on_defined_denominators": self.conditional_on_defined_denominators,
            "solver_method": self.solver_method,
            "optimization_certification": (
                "numerical_milp_exact_witness_only"
                if self.solver_method == "milp"
                else "exact_rational_optimization"
            ),
            "n_scenarios": self.n_scenarios,
            "H_unlinked_known_failures": self.H_unlinked_known_failures,
            "total_allocations_across_scenarios": self.total_allocations_across_scenarios,
            "total_defined_allocations": self.total_defined_allocations,
            "linked_only": self.linked_only,
            "within_stratum_W_hull": self.within_stratum_hull.to_dict(digits=digits)
            if self.within_stratum_hull
            else None,
            "composition_Q_hull": self.composition_hull.to_dict(digits=digits)
            if self.composition_hull
            else None,
            "total_Delta_hull": self.total_contrast_hull.to_dict(digits=digits)
            if self.total_contrast_hull
            else None,
        }


def compute_kitagawa_triple(
    strata: Sequence[StratumC],
    u1_vec: Sequence[int],
    u0_vec: Sequence[int],
) -> tuple[Fraction, Fraction, Fraction]:
    """Compute exact proportion triple (Delta_C, W_C, Q_C) for one completion.

    Raises ZeroDivisionError if any stratum denominator n_{qk} == 0 or period total N_q == 0.
    """
    if len(u1_vec) != len(strata) or len(u0_vec) != len(strata):
        raise ValueError("Witness vector lengths must equal the number of strata")
    for st, u1, u0 in zip(strata, u1_vec, u0_vec):
        ensure_strict_nonneg_int(u1, f"{st.stratum_id}.u1")
        ensure_strict_nonneg_int(u0, f"{st.stratum_id}.u0")
        if u1 > st.c1 or u0 > st.c0:
            raise ValueError(f"Witness exceeds capacity in stratum {st.stratum_id}")
    n1 = [s.l1 + u1 for s, u1 in zip(strata, u1_vec)]
    n0 = [s.l0 + u0 for s, u0 in zip(strata, u0_vec)]
    if any(v == 0 for v in n1) or any(v == 0 for v in n0):
        raise ZeroDivisionError("Zero stratum denominator in Kitagawa decomposition")
    N1 = sum(n1)
    N0 = sum(n0)
    if N1 == 0 or N0 == 0:
        raise ZeroDivisionError("Zero period total denominator in Kitagawa decomposition")

    W_prop = Fraction(0)
    Q_prop = Fraction(0)
    for idx, s in enumerate(strata):
        r1k = Fraction(s.y1, n1[idx])
        r0k = Fraction(s.y0, n0[idx])
        w1k = Fraction(n1[idx], N1)
        w0k = Fraction(n0[idx], N0)
        W_prop += Fraction(1, 2) * (w1k + w0k) * (r1k - r0k)
        Q_prop += Fraction(1, 2) * (r1k + r0k) * (w1k - w0k)

    Delta_prop = Fraction(sum(s.y1 for s in strata), N1) - Fraction(
        sum(s.y0 for s in strata), N0
    )
    if W_prop + Q_prop != Delta_prop:
        raise AssertionError(
            f"Symmetric Kitagawa identity violated: {W_prop} + {Q_prop} != {Delta_prop}"
        )
    return Delta_prop, W_prop, Q_prop


def _witness_dict(
    scenario_id: str,
    strata: Sequence[StratumC],
    u1_vec: Sequence[int],
    u0_vec: Sequence[int],
    u_ext: int,
    digits: int = 2,
) -> dict[str, Any]:
    delta_p, w_p, q_p = compute_kitagawa_triple(strata, u1_vec, u0_vec)
    return {
        "scenario_id": scenario_id,
        "u1": {s.stratum_id: int(u1) for s, u1 in zip(strata, u1_vec)},
        "u0": {s.stratum_id: int(u0) for s, u0 in zip(strata, u0_vec)},
        "u_external": int(u_ext),
        "joint_triple_pp_rounded": {
            "Delta_C": format_fraction_pp(delta_p, digits=digits),
            "W_C": format_fraction_pp(w_p, digits=digits),
            "Q_C": format_fraction_pp(q_p, digits=digits),
        },
        "joint_triple_proportion_rational": {
            "Delta_C": f"{delta_p.numerator}/{delta_p.denominator}",
            "W_C": f"{w_p.numerator}/{w_p.denominator}",
            "Q_C": f"{q_p.numerator}/{q_p.denominator}",
        },
    }


def _solve_fixed_subtotals_dp(
    strata: Sequence[StratumC],
    U1: int,
    U0: int,
    N1: int,
    N0: int,
) -> tuple[tuple[list[int], list[int]], tuple[list[int], list[int]]] | None:
    """Exact rational 2D separable DP for min and max W_C given fixed period subtotals (U1, U0).

    Uses the algebraic identity:
      W_C(u) = 1/2 (Y1/N1 - Y0/N0) + 1/2 sum_k [ (y_{1k}/N0)*(n_{0k}/n_{1k}) - (y_{0k}/N1)*(n_{1k}/n_{0k}) ]
    Since Delta_C is constant for fixed (U1, U0) and Q_C = Delta_C - W_C:
      - argmin W_C == argmax Q_C
      - argmax W_C == argmin Q_C
    """
    K = len(strata)
    # Suffix capacities for pruning
    suf_c1 = [0] * (K + 1)
    suf_c0 = [0] * (K + 1)
    suf_lo1 = [0] * (K + 1)
    suf_lo0 = [0] * (K + 1)
    for i in range(K - 1, -1, -1):
        s = strata[i]
        suf_c1[i] = suf_c1[i + 1] + s.c1
        suf_c0[i] = suf_c0[i + 1] + s.c0
        suf_lo1[i] = suf_lo1[i + 1] + (1 if s.l1 == 0 else 0)
        suf_lo0[i] = suf_lo0[i + 1] + (1 if s.l0 == 0 else 0)

    if U1 < suf_lo1[0] or U1 > suf_c1[0] or U0 < suf_lo0[0] or U0 > suf_c0[0]:
        return None

    # dp[(s1, s0)] = (min_val, min_choices, max_val, max_choices)
    dp: dict[
        tuple[int, int],
        tuple[Fraction, list[tuple[int, int]], Fraction, list[tuple[int, int]]],
    ] = {(0, 0): (Fraction(0), [], Fraction(0), [])}

    for i, st in enumerate(strata):
        lo1 = 1 if st.l1 == 0 else 0
        lo0 = 1 if st.l0 == 0 else 0
        hi1 = min(st.c1, U1)
        hi0 = min(st.c0, U0)
        if lo1 > hi1 or lo0 > hi0:
            return None

        # Precompute exact Fraction stratum term g_i(a, b)
        term_table: list[tuple[int, int, Fraction]] = []
        y1_over_N0 = Fraction(st.y1, N0)
        y0_over_N1 = Fraction(st.y0, N1)
        for a in range(lo1, hi1 + 1):
            n1k = st.l1 + a
            for b in range(lo0, hi0 + 1):
                n0k = st.l0 + b
                g_val = y1_over_N0 * Fraction(n0k, n1k) - y0_over_N1 * Fraction(
                    n1k, n0k
                )
                term_table.append((a, b, g_val))

        next_dp: dict[
            tuple[int, int],
            tuple[Fraction, list[tuple[int, int]], Fraction, list[tuple[int, int]]],
        ] = {}
        rem_lo1, rem_hi1 = suf_lo1[i + 1], suf_c1[i + 1]
        rem_lo0, rem_hi0 = suf_lo0[i + 1], suf_c0[i + 1]

        for (s1, s0), (min_v, min_p, max_v, max_p) in dp.items():
            a_min_req = max(lo1, U1 - rem_hi1 - s1)
            a_max_req = min(hi1, U1 - rem_lo1 - s1)
            b_min_req = max(lo0, U0 - rem_hi0 - s0)
            b_max_req = min(hi0, U0 - rem_lo0 - s0)
            if a_min_req > a_max_req or b_min_req > b_max_req:
                continue
            for a, b, g_val in term_table:
                if a_min_req <= a <= a_max_req and b_min_req <= b <= b_max_req:
                    ns = (s1 + a, s0 + b)
                    cand_min = min_v + g_val
                    cand_max = max_v + g_val
                    prev = next_dp.get(ns)
                    if prev is None:
                        next_dp[ns] = (
                            cand_min,
                            min_p + [(a, b)],
                            cand_max,
                            max_p + [(a, b)],
                        )
                    else:
                        best_min_v, best_min_p, best_max_v, best_max_p = prev
                        if cand_min < best_min_v:
                            best_min_v = cand_min
                            best_min_p = min_p + [(a, b)]
                        if cand_max > best_max_v:
                            best_max_v = cand_max
                            best_max_p = max_p + [(a, b)]
                        next_dp[ns] = (
                            best_min_v,
                            best_min_p,
                            best_max_v,
                            best_max_p,
                        )
        dp = next_dp
        if not dp:
            return None

    final = dp.get((U1, U0))
    if final is None:
        return None
    _, min_pairs, _, max_pairs = final
    min_u1 = [p[0] for p in min_pairs]
    min_u0 = [p[1] for p in min_pairs]
    max_u1 = [p[0] for p in max_pairs]
    max_u0 = [p[1] for p in max_pairs]
    return (min_u1, min_u0), (max_u1, max_u0)


def _build_fixed_subtotal_program(
    strata: Sequence[StratumC],
    U1: int,
    U0: int,
    N1: int,
    N0: int,
) -> tuple[list[tuple[int, int, int]], list[Fraction], csc_matrix, np.ndarray] | None:
    """Construct a sparse multiple-choice program without a dense intermediate.

    Every variable has at most three nonzero constraint coefficients. Objective
    coefficients are computed as Fractions before their conversion for HiGHS.
    """
    for name, value in (("U1", U1), ("U0", U0), ("N1", N1), ("N0", N0)):
        ensure_strict_nonneg_int(value, name)
    if N1 != sum(st.l1 for st in strata) + U1 or N0 != sum(st.l0 for st in strata) + U0:
        raise ValueError("Period denominators must equal linked counts plus allocated failures")
    if not strata or N1 == 0 or N0 == 0:
        return None
    lo1 = [int(st.l1 == 0) for st in strata]
    lo0 = [int(st.l0 == 0) for st in strata]
    if not sum(lo1) <= U1 <= sum(st.c1 for st in strata):
        return None
    if not sum(lo0) <= U0 <= sum(st.c0 for st in strata):
        return None
    K = len(strata)
    var_meta: list[tuple[int, int, int]] = []
    exact_coeffs: list[Fraction] = []
    rows: list[int] = []
    columns: list[int] = []
    data: list[float] = []
    for k, st in enumerate(strata):
        if lo1[k] > st.c1 or lo0[k] > st.c0:
            return None
        for a in range(lo1[k], min(st.c1, U1) + 1):
            for b in range(lo0[k], min(st.c0, U0) + 1):
                j = len(var_meta)
                var_meta.append((k, a, b))
                exact_coeffs.append(
                    Fraction(st.y1 * (st.l0 + b), N0 * (st.l1 + a))
                    - Fraction(st.y0 * (st.l1 + a), N1 * (st.l0 + b))
                )
                rows.append(k)
                columns.append(j)
                data.append(1.0)
                if a:
                    rows.append(K)
                    columns.append(j)
                    data.append(float(a))
                if b:
                    rows.append(K + 1)
                    columns.append(j)
                    data.append(float(b))
    A = csc_matrix((data, (rows, columns)), shape=(K + 2, len(var_meta)))
    rhs = np.array([1.0] * K + [float(U1), float(U0)], dtype=float)
    return var_meta, exact_coeffs, A, rhs


def _decode_milp_witness(
    x_sol: np.ndarray,
    var_meta: Sequence[tuple[int, int, int]],
    strata: Sequence[StratumC],
    U1: int,
    U0: int,
    *,
    integrality_tolerance: float = 1e-7,
) -> tuple[list[int], list[int]]:
    """Reject fractional, duplicate, incomplete or capacity-invalid MILP witnesses."""
    if len(x_sol) != len(var_meta):
        raise ArithmeticError("MILP witness length is inconsistent")
    choices: dict[int, tuple[int, int]] = {}
    for value, (k, a, b) in zip(x_sol, var_meta):
        if not np.isfinite(value):
            raise ArithmeticError("Non-finite MILP decision value")
        rounded = round(float(value))
        if rounded not in (0, 1) or abs(float(value) - rounded) > integrality_tolerance:
            raise ArithmeticError("MILP decision value is not binary within the stated tolerance")
        if rounded:
            if k in choices:
                raise ArithmeticError("MILP witness selects multiple options for one stratum")
            choices[k] = (a, b)
    if set(choices) != set(range(len(strata))):
        raise ArithmeticError("MILP witness does not select exactly one option per stratum")
    u1 = [choices[k][0] for k in range(len(strata))]
    u0 = [choices[k][1] for k in range(len(strata))]
    if sum(u1) != U1 or sum(u0) != U0:
        raise ArithmeticError("MILP witness fails exact integer subtotal constraints")
    # Also validates nonnegative integer values, capacities and positive denominators.
    compute_kitagawa_triple(strata, u1, u0)
    return u1, u0


def _solve_fixed_subtotals_milp(
    strata: Sequence[StratumC],
    U1: int,
    U0: int,
    N1: int,
    N0: int,
    *,
    time_limit: float | None = None,
) -> tuple[tuple[list[int], list[int]], tuple[list[int], list[int]]] | None:
    """Obtain numerical fixed-subtotal extrema using sparse HiGHS MILP.

    Each returned allocation is rechecked against all integer constraints and its
    Kitagawa components are recomputed as exact Fractions. This certifies witness
    feasibility and objective evaluation, NOT exact global optimality. HiGHS uses
    floating-point coefficients and tolerances even with mip_rel_gap=0. An exact
    global certificate requires method='dp' or method='enum'. Solver failure raises
    an exception; it must never silently delete a feasible subtotal from the union.
    """
    built = _build_fixed_subtotal_program(strata, U1, U0, N1, N0)
    if built is None:
        return None
    var_meta, coeffs, A, rhs = built
    n_vars = len(var_meta)
    c_vec = np.array([float(c) for c in coeffs], dtype=float)
    options: dict[str, Any] = {"mip_rel_gap": 0.0}
    if time_limit is not None:
        if time_limit <= 0:
            raise ValueError("time_limit must be positive")
        options["time_limit"] = float(time_limit)
    witnesses = []
    for objective_sign in (1, -1):
        result = milp(
            c=objective_sign * c_vec,
            integrality=np.ones(n_vars, dtype=int),
            bounds=(np.zeros(n_vars), np.ones(n_vars)),
            constraints=LinearConstraint(A, rhs, rhs),
            options=options,
        )
        if not result.success or result.x is None:
            raise RuntimeError(f"Numerical MILP failed (status={result.status}): {result.message}")
        allocation = _decode_milp_witness(result.x, var_meta, strata, U1, U0)
        # Exact objective evaluation and identity validation do not prove optimality.
        compute_kitagawa_triple(strata, *allocation)
        witnesses.append(allocation)
    return witnesses[0], witnesses[1]


def _dp_work_upper_bound(
    scenarios: Sequence[KitagawaScenario], H: int, stop_after: int
) -> int:
    """Conservative transition-count bound used only to guard the auto method."""
    work = 0
    for scenario in scenarios:
        min1 = sum(int(st.l1 == 0) for st in scenario.strata)
        min0 = sum(int(st.l0 == 0) for st in scenario.strata)
        max1 = min(H, sum(st.c1 for st in scenario.strata))
        max0 = min(H, sum(st.c0 for st in scenario.strata))
        for U1 in range(min1, max1 + 1):
            for U0 in range(max(min0, H - scenario.external_capacity - U1), min(max0, H - U1) + 1):
                work += sum(
                    (U1 + 1) * (U0 + 1)
                    * (min(st.c1, U1) + 1) * (min(st.c0, U0) + 1)
                    for st in scenario.strata
                )
                if work > stop_after:
                    return work
    return work


def solve_kitagawa_decomposition(
    scenarios: Sequence[KitagawaScenario],
    H: int,
    *,
    method: Literal["auto", "dp", "milp", "enum"] = "auto",
    restrict_to_defined_denominators: bool = False,
    digits: int = 2,
) -> KitagawaResult:
    """Compute Kitagawa extrema across scenarios with explicit certification scope.

    ``auto`` uses exact rational DP and rejects workloads above a conservative
    transition-count guard. Explicit ``dp`` opts into potentially expensive exact
    work; ``milp`` opts into numerical extrema with exact witness evaluation only.
    The MILP result is not represented as an exact sharp identification interval.
    """
    ensure_strict_nonneg_int(H, "H")
    if not scenarios:
        raise ValueError("At least one KitagawaScenario is required")
    if len({s.scenario_id for s in scenarios}) != len(scenarios):
        raise ValueError("scenario_id must be unique to preserve witness provenance")

    if method not in ("auto", "dp", "milp", "enum"):
        raise ValueError("method must be auto, dp, milp or enum")
    if method == "auto" and _dp_work_upper_bound(scenarios, H, 50_000_000) > 50_000_000:
        raise ValueError(
            "Exact-DP auto workload exceeds the transition guard; choose method='dp' "
            "explicitly for exact optimisation or method='milp' for numerical candidates"
        )
    chosen_method = "dp" if method == "auto" else method
    total_allocs_all = 0
    total_defined_all = 0
    any_undefined = False

    # Linked-only analysis (for scenario 0 if H==0 or linked-only reference on scenarios[0])
    linked_only_info: dict[str, Any] | None = None
    s0 = scenarios[0]
    if all(st.l1 > 0 and st.l0 > 0 for st in s0.strata):
        d_l, w_l, q_l = compute_kitagawa_triple(
            s0.strata, [0] * len(s0.strata), [0] * len(s0.strata)
        )
        linked_only_info = {
            "scenario_id": s0.scenario_id,
            "Delta_C": fraction_to_dict(d_l, digits=digits),
            "W_C": fraction_to_dict(w_l, digits=digits),
            "Q_C": fraction_to_dict(q_l, digits=digits),
        }

    best_delta_min: tuple[Fraction, dict[str, Any]] | None = None
    best_delta_max: tuple[Fraction, dict[str, Any]] | None = None
    best_w_min: tuple[Fraction, dict[str, Any]] | None = None
    best_w_max: tuple[Fraction, dict[str, Any]] | None = None
    best_q_min: tuple[Fraction, dict[str, Any]] | None = None
    best_q_max: tuple[Fraction, dict[str, Any]] | None = None

    def update_extrema(
        scen_id: str,
        strata: Sequence[StratumC],
        u1_v: Sequence[int],
        u0_v: Sequence[int],
        u_ext: int,
    ) -> None:
        nonlocal best_delta_min, best_delta_max, best_w_min, best_w_max, best_q_min, best_q_max
        d_val, w_val, q_val = compute_kitagawa_triple(strata, u1_v, u0_v)
        if best_delta_min is None or d_val < best_delta_min[0]:
            best_delta_min = (
                d_val,
                _witness_dict(scen_id, strata, u1_v, u0_v, u_ext, digits),
            )
        if best_delta_max is None or d_val > best_delta_max[0]:
            best_delta_max = (
                d_val,
                _witness_dict(scen_id, strata, u1_v, u0_v, u_ext, digits),
            )
        if best_w_min is None or w_val < best_w_min[0]:
            best_w_min = (
                w_val,
                _witness_dict(scen_id, strata, u1_v, u0_v, u_ext, digits),
            )
        if best_w_max is None or w_val > best_w_max[0]:
            best_w_max = (
                w_val,
                _witness_dict(scen_id, strata, u1_v, u0_v, u_ext, digits),
            )
        if best_q_min is None or q_val < best_q_min[0]:
            best_q_min = (
                q_val,
                _witness_dict(scen_id, strata, u1_v, u0_v, u_ext, digits),
            )
        if best_q_max is None or q_val > best_q_max[0]:
            best_q_max = (
                q_val,
                _witness_dict(scen_id, strata, u1_v, u0_v, u_ext, digits),
            )

    for scen in scenarios:
        all_caps = [st.c1 for st in scen.strata] + [st.c0 for st in scen.strata]
        if scen.external_capacity > 0:
            all_caps.append(scen.external_capacity)
        scen_total = count_allocations_dp(all_caps, H)
        total_allocs_all += scen_total

        # Count defined allocations (where l_{qk} + u_{qk} >= 1 for all q, k)
        req_shift = sum(1 for st in scen.strata if st.l1 == 0) + sum(
            1 for st in scen.strata if st.l0 == 0
        )
        def_caps = (
            [st.c1 - (1 if st.l1 == 0 else 0) for st in scen.strata]
            + [st.c0 - (1 if st.l0 == 0 else 0) for st in scen.strata]
            + ([scen.external_capacity] if scen.external_capacity > 0 else [])
        )
        scen_defined = (
            0
            if any(c < 0 for c in def_caps)
            else count_allocations_dp(def_caps, H - req_shift)
        )
        total_defined_all += scen_defined
        if scen_defined < scen_total:
            any_undefined = True
            if not restrict_to_defined_denominators:
                continue

        if scen_defined == 0:
            continue

        if chosen_method == "enum":
            K = len(scen.strata)
            # Enumerate all vectors (u1_0..u1_{K-1}, u0_0..u0_{K-1}, u_ext)
            groups_enum = (
                [
                    GroupB(f"1_{i}", st.l1, st.y1, st.c1)
                    for i, st in enumerate(scen.strata)
                ]
                + [
                    GroupB(f"0_{i}", st.l0, st.y0, st.c0)
                    for i, st in enumerate(scen.strata)
                ]
                + (
                    [GroupB("ext", 0, 0, scen.external_capacity)]
                    if scen.external_capacity > 0
                    else []
                )
            )
            from .operator_b import enumerate_operator_b_allocations

            for alloc in enumerate_operator_b_allocations(groups_enum, H):
                u1_v = [alloc[f"1_{i}"] for i in range(K)]
                u0_v = [alloc[f"0_{i}"] for i in range(K)]
                if any(st.l1 + u1_v[i] == 0 or st.l0 + u0_v[i] == 0 for i, st in enumerate(scen.strata)):
                    continue
                u_ext = alloc.get("ext", 0)
                update_extrema(scen.scenario_id, scen.strata, u1_v, u0_v, u_ext)
        else:
            L1 = sum(st.l1 for st in scen.strata)
            L0 = sum(st.l0 for st in scen.strata)
            min_U1 = sum(1 for st in scen.strata if st.l1 == 0)
            max_U1 = min(H, sum(st.c1 for st in scen.strata))
            min_U0 = sum(1 for st in scen.strata if st.l0 == 0)
            max_U0 = min(H, sum(st.c0 for st in scen.strata))

            for U1 in range(min_U1, max_U1 + 1):
                u0_lo = max(min_U0, H - scen.external_capacity - U1)
                u0_hi = min(max_U0, H - U1)
                for U0 in range(u0_lo, u0_hi + 1):
                    u_ext = H - U1 - U0
                    N1 = L1 + U1
                    N0 = L0 + U0
                    if chosen_method == "milp":
                        pair_sol = _solve_fixed_subtotals_milp(
                            scen.strata, U1, U0, N1, N0
                        )
                    else:
                        pair_sol = _solve_fixed_subtotals_dp(
                            scen.strata, U1, U0, N1, N0
                        )
                    if pair_sol is None:
                        continue
                    (min_u1, min_u0), (max_u1, max_u0) = pair_sol
                    # Remember: for fixed (U1, U0), min_W == max_Q and max_W == min_Q,
                    # and BOTH share the exact same Delta_C(U1, U0)!
                    update_extrema(scen.scenario_id, scen.strata, min_u1, min_u0, u_ext)
                    update_extrema(scen.scenario_id, scen.strata, max_u1, max_u0, u_ext)

    if total_allocs_all == 0:
        return KitagawaResult(
            feasible=False,
            defined=False,
            conditional_on_defined_denominators=False,
            solver_method=chosen_method,
            n_scenarios=len(scenarios),
            H_unlinked_known_failures=H,
            total_allocations_across_scenarios=0,
            total_defined_allocations=0,
            linked_only=linked_only_info,
            within_stratum_hull=None,
            composition_hull=None,
            total_contrast_hull=None,
        )

    if any_undefined and not restrict_to_defined_denominators:
        return KitagawaResult(
            feasible=True,
            defined=False,
            conditional_on_defined_denominators=False,
            solver_method=chosen_method,
            n_scenarios=len(scenarios),
            H_unlinked_known_failures=H,
            total_allocations_across_scenarios=total_allocs_all,
            total_defined_allocations=total_defined_all,
            linked_only=linked_only_info,
            within_stratum_hull=None,
            composition_hull=None,
            total_contrast_hull=None,
        )

    if (
        best_w_min is None
        or best_w_max is None
        or best_q_min is None
        or best_q_max is None
        or best_delta_min is None
        or best_delta_max is None
    ):
        return KitagawaResult(
            feasible=True,
            defined=False,
            conditional_on_defined_denominators=restrict_to_defined_denominators,
            solver_method=chosen_method,
            n_scenarios=len(scenarios),
            H_unlinked_known_failures=H,
            total_allocations_across_scenarios=total_allocs_all,
            total_defined_allocations=0,
            linked_only=linked_only_info,
            within_stratum_hull=None,
            composition_hull=None,
            total_contrast_hull=None,
        )

    return KitagawaResult(
        feasible=True,
        defined=True,
        conditional_on_defined_denominators=any_undefined,
        solver_method=chosen_method,
        n_scenarios=len(scenarios),
        H_unlinked_known_failures=H,
        total_allocations_across_scenarios=total_allocs_all,
        total_defined_allocations=total_defined_all,
        linked_only=linked_only_info,
        within_stratum_hull=IntervalHull(
            lower_prop=best_w_min[0],
            upper_prop=best_w_max[0],
            witness_min=best_w_min[1],
            witness_max=best_w_max[1],
        ),
        composition_hull=IntervalHull(
            lower_prop=best_q_min[0],
            upper_prop=best_q_max[0],
            witness_min=best_q_min[1],
            witness_max=best_q_max[1],
        ),
        total_contrast_hull=IntervalHull(
            lower_prop=best_delta_min[0],
            upper_prop=best_delta_max[0],
            witness_min=best_delta_min[1],
            witness_max=best_delta_max[1],
        ),
    )


@dataclass(frozen=True)
class BatchRecordC:
    """Single imaging/experimental batch record for leave-one-batch-out sensitivity."""

    batch_id: str
    period: int  # 1 or 0
    l_linked: int
    y_success: int
    d_capacity: int

    def __post_init__(self) -> None:
        if self.period not in (0, 1):
            raise ValueError(f"period must be 0 or 1, got {self.period!r}")
        ensure_strict_nonneg_int(self.l_linked, f"{self.batch_id}.l_linked")
        ensure_strict_nonneg_int(self.y_success, f"{self.batch_id}.y_success")
        ensure_strict_nonneg_int(self.d_capacity, f"{self.batch_id}.d_capacity")
        if self.y_success > self.l_linked:
            raise ValueError(f"{self.batch_id}: y_success > l_linked")


@dataclass(frozen=True)
class BatchOmissionResult:
    """Exact closed-form result for full cohort and leave-one-batch-out projections."""

    feasible: bool
    H_unlinked_known_failures: int
    n_batch_allocations: int
    full_cohort: OperatorBResult
    omissions: dict[str, OperatorBResult]

    def to_dict(self, *, digits: int = 2) -> dict[str, Any]:
        return {
            "operator": "C_batch_omission",
            "feasible": self.feasible,
            "H_unlinked_known_failures": self.H_unlinked_known_failures,
            "n_batch_allocations": self.n_batch_allocations,
            "full_cohort": self.full_cohort.to_dict(digits=digits),
            "omissions": {
                bid: res.to_dict(digits=digits) for bid, res in self.omissions.items()
            },
        }


def solve_batch_omission(
    batches: Sequence[BatchRecordC], H: int
) -> BatchOmissionResult:
    """Compute exact closed-form bounds for full cohort and each batch omission.

    Omission of batch j* projects complete batch allocations v in F_C^D onto remaining
    batches, retaining H_{(-j*)} = H - v_{j*} failures. Mathematically, this reduces
    exactly to a 3-group Operator B problem where batch j* acts as an external capacity
    group of size d_{j*}!
    """
    ensure_strict_nonneg_int(H, "H")
    seen_ids = set()
    for b in batches:
        if b.batch_id in seen_ids:
            raise ValueError(f"Duplicate batch_id: {b.batch_id!r}")
        seen_ids.add(b.batch_id)

    n_batch_allocs = count_allocations_dp([b.d_capacity for b in batches], H)
    p1_batches = [b for b in batches if b.period == 1]
    p0_batches = [b for b in batches if b.period == 0]

    full_groups = [
        GroupB(
            "1",
            sum(b.l_linked for b in p1_batches),
            sum(b.y_success for b in p1_batches),
            sum(b.d_capacity for b in p1_batches),
        ),
        GroupB(
            "0",
            sum(b.l_linked for b in p0_batches),
            sum(b.y_success for b in p0_batches),
            sum(b.d_capacity for b in p0_batches),
        ),
    ]
    full_res = solve_operator_b(full_groups, H, focal_group_1="1", focal_group_0="0")

    omissions: dict[str, OperatorBResult] = {}
    for b_omit in batches:
        rem_p1 = [b for b in p1_batches if b.batch_id != b_omit.batch_id]
        rem_p0 = [b for b in p0_batches if b.batch_id != b_omit.batch_id]
        omit_groups = [
            GroupB(
                "1",
                sum(b.l_linked for b in rem_p1),
                sum(b.y_success for b in rem_p1),
                sum(b.d_capacity for b in rem_p1),
            ),
            GroupB(
                "0",
                sum(b.l_linked for b in rem_p0),
                sum(b.y_success for b in rem_p0),
                sum(b.d_capacity for b in rem_p0),
            ),
            GroupB(
                f"omitted_{b_omit.batch_id}",
                b_omit.l_linked,
                b_omit.y_success,
                b_omit.d_capacity,
            ),
        ]
        omissions[b_omit.batch_id] = solve_operator_b(
            omit_groups, H, focal_group_1="1", focal_group_0="0"
        )

    return BatchOmissionResult(
        feasible=n_batch_allocs > 0,
        H_unlinked_known_failures=H,
        n_batch_allocations=n_batch_allocs,
        full_cohort=full_res,
        omissions=omissions,
    )


def reconcile_count_pairs(
    pairs: Sequence[dict[str, Any]],
) -> dict[str, Any]:
    """Compare matched numerator-denominator integer pairs across two sources."""
    records: list[dict[str, Any]] = []
    n_matched = 0
    n_discrepant = 0
    for item in pairs:
        label = str(item["label"])
        ya = ensure_strict_nonneg_int(item["y_a"], f"{label}.y_a")
        na = ensure_strict_nonneg_int(item["n_a"], f"{label}.n_a")
        yb = ensure_strict_nonneg_int(item["y_b"], f"{label}.y_b")
        nb = ensure_strict_nonneg_int(item["n_b"], f"{label}.n_b")
        matched = (ya == yb) and (na == nb)
        if matched:
            n_matched += 1
        else:
            n_discrepant += 1
        records.append(
            {
                "label": label,
                "source_a": f"{ya}/{na}",
                "source_b": f"{yb}/{nb}",
                "delta_y": ya - yb,
                "delta_n": na - nb,
                "status": "matched_exactly" if matched else "discrepant_integer_pair",
            }
        )
    return {
        "n_checked": len(records),
        "n_matched": n_matched,
        "n_discrepant": n_discrepant,
        "records": records,
    }
