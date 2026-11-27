#!/usr/bin/env python3
"""Time explicitly synthetic Kitagawa problems; no source-paper data are used.

The large benchmark fixes the period subtotals. It is not the union over all
subtotals. Solver times are measurements, not deterministic scientific results.
"""
from __future__ import annotations

import argparse
import json
import platform
from dataclasses import asdict
from pathlib import Path
from statistics import median
import sys
from time import perf_counter_ns


def arguments():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--destination", type=Path, default=Path("reports/operator_c_benchmark.json"))
    parser.add_argument("--repeats", type=int, default=3)
    parser.add_argument("--time-limit-seconds", type=float, default=30)
    return parser.parse_args()


def main() -> int:
    args = arguments()
    if args.repeats < 1 or args.time_limit_seconds <= 0:
        raise SystemExit("repeats and time-limit-seconds must be positive")
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "embryo_piaudit" / "src"))
    import numpy as np
    import scipy
    from scipy.optimize import LinearConstraint, milp
    from scipy.sparse import csc_matrix
    from embryo_piaudit.operator_c import (
        StratumC, KitagawaScenario, _build_fixed_subtotal_program,
        _decode_milp_witness, compute_kitagawa_triple, solve_kitagawa_decomposition,
    )

    def scenario(N, H, K, capacity):
        q, r = divmod(N-H, 2*K)
        linked = [q + int(i < r) for i in range(2*K)]
        return KitagawaScenario(
            f"synthetic_N{N}_K{K}_H{H}",
            tuple(StratumC(str(k), linked[k], 180+11*k, capacity,
                          linked[K+k], 200+13*k, capacity) for k in range(K)),
        )

    def ms(start):
        return (perf_counter_ns() - start) / 1_000_000

    def assemble_dense(metadata, K):
        # Deliberate benchmark baseline only; production operator uses CSC directly.
        matrix = np.zeros((K+2, len(metadata)), dtype=float)
        for j, (k, a, b) in enumerate(metadata):
            matrix[k, j], matrix[K, j], matrix[K+1, j] = 1.0, a, b
        return matrix

    def assemble_sparse(metadata, K):
        rows, cols, data = [], [], []
        for j, (k, a, b) in enumerate(metadata):
            rows.append(k); cols.append(j); data.append(1.0)
            if a:
                rows.append(K); cols.append(j); data.append(float(a))
            if b:
                rows.append(K+1); cols.append(j); data.append(float(b))
        return csc_matrix((data, (rows, cols)), shape=(K+2, len(metadata)))

    report = {
        "data_type": "synthetic_computational_benchmark_not_empirical_paper_data",
        "clock": "perf_counter_ns",
        "environment": {"python": platform.python_version(), "numpy": np.__version__,
                        "scipy": scipy.__version__, "platform": platform.system(),
                        "machine": platform.machine()},
        "repeats": args.repeats,
        "fixed_subtotal_comparison": {},
        "full_union_comparison": {},
        "limitations": [
            "Elapsed times vary by machine and concurrent workload.",
            "Dense and sparse timings include scipy conversion and HiGHS optimization, not only linear algebra.",
            "Matrix-storage bytes are array storage only, not process peak RAM.",
            "The large problem fixes U1=250 and U0=250; its time is not a full-union bound for H=500.",
            "MILP witness feasibility/objectives are exact; global exact optimality is not certified by HiGHS.",
            "The N=10000,K=10,H=500 full union and its exact DP were not timed in this bounded benchmark.",
        ],
    }
    # Warm the solver once on a distinct tiny synthetic problem; no warm-up time is reported.
    milp(np.array([1.0, 2.0]), integrality=np.ones(2), bounds=(np.zeros(2), np.ones(2)),
         constraints=LinearConstraint(np.array([[1.0, 1.0]]), [1.0], [1.0]),
         options={"mip_rel_gap": 0.0})
    large = scenario(10000, 500, 10, 50)
    U1 = U0 = 250
    N1 = sum(st.l1 for st in large.strata) + U1
    N0 = sum(st.l0 for st in large.strata) + U0
    start = perf_counter_ns()
    metadata, exact_coeffs, initial_sparse, rhs = _build_fixed_subtotal_program(large.strata, U1, U0, N1, N0)
    common_build_ms = ms(start)
    coefficients = np.array([float(x) for x in exact_coeffs])
    large_report = {
        "scope": "fixed_period_subtotals_only",
        "N_completed": 10000, "N_linked": 9500, "K_strata": 10, "H": 500,
        "U1": U1, "U0": U0, "N1": N1, "N0": N0,
        "strata": [asdict(st) for st in large.strata],
        "n_variables": len(metadata), "constraint_shape": list(initial_sparse.shape),
        "nnz": initial_sparse.nnz,
        "common_exact_coefficient_and_sparse_program_build_ms": common_build_ms,
        "runs": [],
    }
    matrix_bytes = {}
    for repeat in range(args.repeats):
        # Alternate ordering to reduce a fixed ordering confound.
        methods = ("dense", "sparse") if repeat % 2 == 0 else ("sparse", "dense")
        for method in methods:
            start = perf_counter_ns()
            matrix = assemble_dense(metadata, 10) if method == "dense" else assemble_sparse(metadata, 10)
            assembly_ms = ms(start)
            if method == "dense":
                storage = matrix.nbytes
            else:
                storage = matrix.data.nbytes + matrix.indices.nbytes + matrix.indptr.nbytes
            matrix_bytes[method] = int(storage)
            run = {"repeat": repeat+1, "matrix_format": method,
                   "assembly_ms": assembly_ms, "matrix_storage_bytes": int(storage), "solves": []}
            for sign, direction in ((1, "minimize_W"), (-1, "maximize_W")):
                start = perf_counter_ns()
                result = milp(sign*coefficients, integrality=np.ones(len(metadata), dtype=int),
                              bounds=(np.zeros(len(metadata)), np.ones(len(metadata))),
                              constraints=LinearConstraint(matrix, rhs, rhs),
                              options={"mip_rel_gap": 0.0, "time_limit": args.time_limit_seconds})
                elapsed = ms(start)
                solve = {"direction": direction, "elapsed_ms": elapsed,
                         "status_code": int(result.status), "success": bool(result.success),
                         "message": str(result.message),
                         "mip_gap": float(result.mip_gap) if getattr(result, "mip_gap", None) is not None else None}
                if result.x is not None:
                    u1, u0 = _decode_milp_witness(result.x, metadata, large.strata, U1, U0)
                    d, w, q = compute_kitagawa_triple(large.strata, u1, u0)
                    solve["witness"] = {"u1": u1, "u0": u0}
                    solve["exact_evaluation"] = {"Delta": str(d), "W": str(w), "Q": str(q)}
                run["solves"].append(solve)
                print(f"large fixed subtotal {method} repeat {repeat+1} {direction}: {elapsed:.3f} ms, status {result.status}", flush=True)
            run["two_solve_ms"] = sum(s["elapsed_ms"] for s in run["solves"])
            large_report["runs"].append(run)
    large_report["summary"] = {}
    for method in ("dense", "sparse"):
        runs = [r for r in large_report["runs"] if r["matrix_format"] == method]
        large_report["summary"][method] = {
            "median_assembly_ms": median(r["assembly_ms"] for r in runs),
            "median_two_solve_ms": median(r["two_solve_ms"] for r in runs),
            "matrix_storage_bytes": matrix_bytes[method],
            "all_solves_successful": all(s["success"] for r in runs for s in r["solves"]),
        }
    successful = [s for r in large_report["runs"] for s in r["solves"] if s["success"]]
    large_report["dense_sparse_exact_objective_agreement"] = all(
        len({s["exact_evaluation"]["W"] for s in successful if s["direction"] == direction}) == 1
        for direction in ("minimize_W", "maximize_W")
    ) if len(successful) == 4*args.repeats else False
    report["fixed_subtotal_comparison"] = large_report

    small = scenario(10000, 20, 10, 3)
    union_report = {"scope": "full_union_over_all_feasible_subtotals",
                    "N_completed": 10000, "K_strata": 10, "H": 20,
                    "strata": [asdict(st) for st in small.strata], "runs": []}
    bounds = {}
    for repeat in range(args.repeats):
        for method in (("dp", "milp") if repeat % 2 == 0 else ("milp", "dp")):
            start = perf_counter_ns()
            result = solve_kitagawa_decomposition([small], 20, method=method)
            elapsed = ms(start)
            bounds[method] = result.to_dict()
            union_report["runs"].append({"repeat": repeat+1, "method": method, "elapsed_ms": elapsed})
            print(f"small full union {method} repeat {repeat+1}: {elapsed:.3f} ms", flush=True)
    union_report["summary"] = {method: {"median_ms": median(r["elapsed_ms"] for r in union_report["runs"] if r["method"] == method)} for method in ("dp", "milp")}
    union_report["results"] = bounds
    union_report["exact_dp_agreement_for_this_fixture"] = all(
        bounds["dp"][component][edge]["proportion_rational"] == bounds["milp"][component][edge]["proportion_rational"]
        for component in ("within_stratum_W_hull", "composition_Q_hull", "total_Delta_hull")
        for edge in ("lower", "upper")
    )
    report["full_union_comparison"] = union_report
    args.destination.parent.mkdir(parents=True, exist_ok=True)
    args.destination.write_text(json.dumps(report, ensure_ascii=False, indent=2)+"\n", encoding="utf-8")
    print(f"Wrote {args.destination.name}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
