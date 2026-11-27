"""Operator A: Exact finite-cohort bounds from unpaired two-stage developmental margins."""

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
class StratumA:
    """Single disjoint experiment-by-group-by-subtype developmental margin record."""

    stratum_id: str
    group: str  # "1" or "0"
    N: int
    M: int
    B: int
    experiment_id: str | None = None
    subtype_id: str | None = None

    def __post_init__(self) -> None:
        if not self.stratum_id or not isinstance(self.stratum_id, str):
            raise ValueError("stratum_id must be a non-empty string")
        if str(self.group) not in ("1", "0"):
            raise ValueError(f"group must be '1' or '0', got {self.group!r}")
        ensure_strict_nonneg_int(self.N, f"{self.stratum_id}.N")
        ensure_strict_nonneg_int(self.M, f"{self.stratum_id}.M")
        ensure_strict_nonneg_int(self.B, f"{self.stratum_id}.B")


@dataclass(frozen=True)
class OperatorAResult:
    """Exact rational result for Operator A."""

    feasible: bool
    defined: bool
    reason: str
    n_strata: int
    group1_totals: dict[str, int]
    group0_totals: dict[str, int]
    group1_overlap_bounds: tuple[int, int] | None
    group0_overlap_bounds: tuple[int, int] | None
    group1_rate_bounds: tuple[Fraction, Fraction] | None
    group0_rate_bounds: tuple[Fraction, Fraction] | None
    contrast_hull: IntervalHull | None
    stratum_bounds: list[dict[str, Any]]

    def to_dict(self, *, digits: int = 2) -> dict[str, Any]:
        out: dict[str, Any] = {
            "operator": "A",
            "feasible": self.feasible,
            "defined": self.defined,
            "reason": self.reason,
            "n_strata": self.n_strata,
            "group1_totals": self.group1_totals,
            "group0_totals": self.group0_totals,
            "group1_overlap_bounds": list(self.group1_overlap_bounds)
            if self.group1_overlap_bounds
            else None,
            "group0_overlap_bounds": list(self.group0_overlap_bounds)
            if self.group0_overlap_bounds
            else None,
        }
        if self.group1_rate_bounds and self.group0_rate_bounds and self.contrast_hull:
            r1_l, r1_u = self.group1_rate_bounds
            r0_l, r0_u = self.group0_rate_bounds
            out["group1_rate_pct"] = {
                "lower": fraction_to_dict(r1_l, digits=digits, signed_pp=False),
                "upper": fraction_to_dict(r1_u, digits=digits, signed_pp=False),
            }
            out["group0_rate_pct"] = {
                "lower": fraction_to_dict(r0_l, digits=digits, signed_pp=False),
                "upper": fraction_to_dict(r0_u, digits=digits, signed_pp=False),
            }
            out["contrast_hull"] = self.contrast_hull.to_dict(digits=digits)
        else:
            out["group1_rate_pct"] = None
            out["group0_rate_pct"] = None
            out["contrast_hull"] = None
        out["stratum_bounds"] = self.stratum_bounds
        return out


def _cell_table(N: int, M: int, B: int, x: int) -> list[list[int]]:
    """Construct 2x2 cell table [[x, M - x], [B - x, N - M - B + x]]."""
    c00 = x
    c01 = M - x
    c10 = B - x
    c11 = N - M - B + x
    if min(c00, c01, c10, c11) < 0 or (c00 + c01 + c10 + c11) != N:
        raise AssertionError("2x2 table conservation or non-negativity violated")
    return [[c00, c01], [c10, c11]]


def solve_operator_a(strata: Sequence[StratumA]) -> OperatorAResult:
    """Compute exact rational Fréchet bounds on unpaired developmental margins.

    For each stratum (j, g, k):
      L_jgk = max(0, M_jgk + B_jgk - N_jgk)
      U_jgk = min(M_jgk, B_jgk)
    Aggregated conditional rate bounds over M_g = sum_{j,k} M_jgk > 0:
      r_g^L = (sum L_jgk) / M_g,  r_g^U = (sum U_jgk) / M_g
    Contrast (group 1 minus group 0):
      I_A = 100 * [r_1^L - r_0^U, r_1^U - r_0^L].
    """
    if not strata:
        return OperatorAResult(
            feasible=False,
            defined=False,
            reason="Empty strata sequence",
            n_strata=0,
            group1_totals={"N": 0, "M": 0, "B": 0},
            group0_totals={"N": 0, "M": 0, "B": 0},
            group1_overlap_bounds=None,
            group0_overlap_bounds=None,
            group1_rate_bounds=None,
            group0_rate_bounds=None,
            contrast_hull=None,
            stratum_bounds=[],
        )

    seen_ids: set[str] = set()
    for s in strata:
        if s.stratum_id in seen_ids:
            raise ValueError(f"Duplicate stratum_id: {s.stratum_id!r}")
        seen_ids.add(s.stratum_id)

    infeasible_reasons: list[str] = []
    stratum_records: list[dict[str, Any]] = []
    totals = {
        "1": {"N": 0, "M": 0, "B": 0, "L": 0, "U": 0},
        "0": {"N": 0, "M": 0, "B": 0, "L": 0, "U": 0},
    }

    for s in strata:
        g = str(s.group)
        totals[g]["N"] += s.N
        totals[g]["M"] += s.M
        totals[g]["B"] += s.B
        if s.M > s.N or s.B > s.N:
            infeasible_reasons.append(
                f"Stratum {s.stratum_id}: margin exceeds enrolled count (N={s.N}, M={s.M}, B={s.B})"
            )
            continue
        L_val = max(0, s.M + s.B - s.N)
        U_val = min(s.M, s.B)
        totals[g]["L"] += L_val
        totals[g]["U"] += U_val
        stratum_records.append(
            {
                "stratum_id": s.stratum_id,
                "group": g,
                "experiment_id": s.experiment_id,
                "subtype_id": s.subtype_id,
                "N": s.N,
                "M": s.M,
                "B": s.B,
                "L": L_val,
                "U": U_val,
                "table_at_L": _cell_table(s.N, s.M, s.B, L_val),
                "table_at_U": _cell_table(s.N, s.M, s.B, U_val),
            }
        )

    g1_summary = {k: totals["1"][k] for k in ("N", "M", "B")}
    g0_summary = {k: totals["0"][k] for k in ("N", "M", "B")}

    if infeasible_reasons:
        return OperatorAResult(
            feasible=False,
            defined=False,
            reason="; ".join(infeasible_reasons),
            n_strata=len(strata),
            group1_totals=g1_summary,
            group0_totals=g0_summary,
            group1_overlap_bounds=None,
            group0_overlap_bounds=None,
            group1_rate_bounds=None,
            group0_rate_bounds=None,
            contrast_hull=None,
            stratum_bounds=stratum_records,
        )

    M1 = totals["1"]["M"]
    M0 = totals["0"]["M"]
    L1, U1 = totals["1"]["L"], totals["1"]["U"]
    L0, U0 = totals["0"]["L"], totals["0"]["U"]

    if M1 == 0 or M0 == 0:
        return OperatorAResult(
            feasible=True,
            defined=False,
            reason=f"Zero first-stage denominator (M1={M1}, M0={M0}); conditional rate undefined",
            n_strata=len(strata),
            group1_totals=g1_summary,
            group0_totals=g0_summary,
            group1_overlap_bounds=(L1, U1),
            group0_overlap_bounds=(L0, U0),
            group1_rate_bounds=None,
            group0_rate_bounds=None,
            contrast_hull=None,
            stratum_bounds=stratum_records,
        )

    r1_l = Fraction(L1, M1)
    r1_u = Fraction(U1, M1)
    r0_l = Fraction(L0, M0)
    r0_u = Fraction(U0, M0)

    lower_contrast = r1_l - r0_u
    upper_contrast = r1_u - r0_l

    witness_min = {
        "rule": "x_j1k = L_j1k for group 1, x_j0k = U_j0k for group 0",
        "group1_overlap_sum": L1,
        "group1_denominator": M1,
        "group0_overlap_sum": U0,
        "group0_denominator": M0,
        "stratum_overlaps": {
            rec["stratum_id"]: (rec["L"] if rec["group"] == "1" else rec["U"])
            for rec in stratum_records
        },
    }
    witness_max = {
        "rule": "x_j1k = U_j1k for group 1, x_j0k = L_j0k for group 0",
        "group1_overlap_sum": U1,
        "group1_denominator": M1,
        "group0_overlap_sum": L0,
        "group0_denominator": M0,
        "stratum_overlaps": {
            rec["stratum_id"]: (rec["U"] if rec["group"] == "1" else rec["L"])
            for rec in stratum_records
        },
    }

    hull = IntervalHull(
        lower_prop=lower_contrast,
        upper_prop=upper_contrast,
        witness_min=witness_min,
        witness_max=witness_max,
    )

    return OperatorAResult(
        feasible=True,
        defined=True,
        reason="Exact stratum-constrained Fréchet bounds computed",
        n_strata=len(strata),
        group1_totals=g1_summary,
        group0_totals=g0_summary,
        group1_overlap_bounds=(L1, U1),
        group0_overlap_bounds=(L0, U0),
        group1_rate_bounds=(r1_l, r1_u),
        group0_rate_bounds=(r0_l, r0_u),
        contrast_hull=hull,
        stratum_bounds=stratum_records,
    )


def solve_operator_a_loeo(
    strata: Sequence[StratumA], *, digits: int = 2
) -> dict[str, Any]:
    """Compute per-experiment intervals and leave-one-experiment-out (LOEO) sensitivity."""
    pooled = solve_operator_a(strata)
    exp_ids: list[str] = []
    seen: set[str] = set()
    for s in strata:
        if s.experiment_id is not None and s.experiment_id not in seen:
            seen.add(s.experiment_id)
            exp_ids.append(s.experiment_id)

    per_experiment: list[dict[str, Any]] = []
    loeo_runs: list[dict[str, Any]] = []
    loeo_lowers: list[tuple[Fraction, str]] = []
    loeo_uppers: list[tuple[Fraction, str]] = []

    for eid in exp_ids:
        only_e = [s for s in strata if s.experiment_id == eid]
        res_e = solve_operator_a(only_e)
        rec_e: dict[str, Any] = {
            "experiment_id": eid,
            "feasible": res_e.feasible,
            "defined": res_e.defined,
        }
        if res_e.defined and res_e.contrast_hull is not None:
            rec_e["lower_pp_rounded"] = format_fraction_pp(
                res_e.contrast_hull.lower_prop, digits=digits
            )
            rec_e["upper_pp_rounded"] = format_fraction_pp(
                res_e.contrast_hull.upper_prop, digits=digits
            )
            rec_e["direction"] = res_e.contrast_hull.direction.value
            rec_e["hull"] = res_e.contrast_hull.to_dict(digits=digits)
        else:
            rec_e["reason"] = res_e.reason
        per_experiment.append(rec_e)

        omitted_e = [s for s in strata if s.experiment_id != eid]
        res_omit = solve_operator_a(omitted_e)
        rec_o: dict[str, Any] = {
            "omitted_experiment_id": eid,
            "feasible": res_omit.feasible,
            "defined": res_omit.defined,
        }
        if res_omit.defined and res_omit.contrast_hull is not None:
            loeo_lowers.append((res_omit.contrast_hull.lower_prop, eid))
            loeo_uppers.append((res_omit.contrast_hull.upper_prop, eid))
            rec_o["lower_pp_rounded"] = format_fraction_pp(
                res_omit.contrast_hull.lower_prop, digits=digits
            )
            rec_o["upper_pp_rounded"] = format_fraction_pp(
                res_omit.contrast_hull.upper_prop, digits=digits
            )
            rec_o["direction"] = res_omit.contrast_hull.direction.value
            rec_o["hull"] = res_omit.contrast_hull.to_dict(digits=digits)
        else:
            rec_o["reason"] = res_omit.reason
        loeo_runs.append(rec_o)

    envelope = None
    if loeo_lowers and loeo_uppers:
        min_lo, min_eid = min(loeo_lowers, key=lambda x: x[0])
        max_up, max_eid = max(loeo_uppers, key=lambda x: x[0])
        envelope = {
            "lower": fraction_to_dict(min_lo, digits=digits, signed_pp=True),
            "upper": fraction_to_dict(max_up, digits=digits, signed_pp=True),
            "attained_by_omitting_for_min": min_eid,
            "attained_by_omitting_for_max": max_eid,
        }

    return {
        "pooled": pooled.to_dict(digits=digits),
        "n_experiments": len(exp_ids),
        "per_experiment": per_experiment,
        "leave_one_experiment_out": loeo_runs,
        "loeo_envelope": envelope,
    }
