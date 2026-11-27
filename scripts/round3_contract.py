#!/usr/bin/env python3
"""Round 3 scope and Operator C policy guards, without changing Schema v2.0.0.

The legacy top-level C label is retained as an archival fact. Aggregation must
use the two explicit submode labels. The stricter new-batch label is computed
only as a validation expectation; this module never rewrites audit documents.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
from collections import Counter
from pathlib import Path


SCHEMA_SHA256 = "19134a04c7f20f371a280ddf32b82a321701a0775ecc6860d0449d3bac313280"
OPERATOR_C = "operator_C_batch_and_reconciliation"
ROUND3_EXPECTED = {
    "PMC13627692": 69,
    "PMC13009206": 73,
    "PMC13153255": 77,
    "PMC13065755": 78,
    "PMC13737210": 81,
    "PMC11213519": 84,
    "PMC12828018": 85,
    "PMC12687725": 89,
    "PMC11906357": 93,
}
ROUND2_IDS = (
    "PMC12913626", "PMC10940163", "PMC12357936", "PMC9388523",
    "PMC11087473", "PMC8217501", "PMC12848575", "PMC12787582",
    "PMC12807875",
)


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def verify_schema_lock(root: Path) -> None:
    if sha256(root / "audit_tools/audit_schema.json") != SCHEMA_SHA256:
        raise ValueError("Frozen Schema v2.0.0 digest differs from the authorized baseline")


def verify_pending_registry(rows: list[dict]) -> None:
    """Validate the accepted pre-Round-3 registry, not a completed registry."""
    pending = [row for row in rows if row["formal_audit_status"] == "pending"]
    actual = {row["pmcid"]: int(row["shortlist_rank"]) for row in pending}
    if len(pending) != len(ROUND3_EXPECTED) or actual != ROUND3_EXPECTED:
        raise ValueError("Pending PMCID/rank set differs from the authorized nine-paper scope")
    for row in pending:
        if row["evidence_channel"] != "supplement_xlsx_csv":
            raise ValueError("Round 3 pending paper has an unauthorized evidence channel")
        if str(row["in_original_methodology_paper"]).lower() != "false":
            raise ValueError("Round 3 pending papers must all be external")


def c_submode_states(operator_c: dict) -> dict[str, str]:
    """Require explicit submodes; never infer them from a legacy top-level label."""
    states = operator_c.get("submode_status")
    if not isinstance(states, dict):
        raise ValueError("Operator C requires explicit submode_status")
    for name in ("source_reconciliation", "batch_decomposition"):
        if not isinstance(states.get(name), str) or not states[name].strip():
            raise ValueError("Operator C submode status missing: " + name)
    return {name: states[name] for name in ("source_reconciliation", "batch_decomposition")}


def expected_round3_c_top_level(operator_c: dict) -> str:
    states = c_submode_states(operator_c)
    return "ready" if states["batch_decomposition"] == "ready" else "applicable_missing_inputs"


def validate_round3_c(operator_c: dict) -> None:
    expected = expected_round3_c_top_level(operator_c)
    if operator_c.get("execution_status") != expected:
        raise ValueError("Round 3 C top-level status must follow batch_decomposition only: " + expected)
    if expected == "ready" and not operator_c.get("batches_and_strata"):
        raise ValueError("Ready C batch decomposition requires anchored strata")


def validate_new_audit_identity_and_c(document: dict) -> None:
    """Additional policy guard; the unchanged JSON Schema is still mandatory."""
    metadata = document["metadata"]
    if metadata.get("pmcid") not in ROUND3_EXPECTED:
        raise ValueError("Audit is outside the authorized Round 3 nine-paper set")
    if metadata.get("evidence_channel") != "supplement_xlsx_csv":
        raise ValueError("Round 3 evidence_channel must be supplement_xlsx_csv")
    if metadata.get("in_original_methodology_paper") is not False:
        raise ValueError("Round 3 audits must be external")
    validate_round3_c(document["operator_inputs"][OPERATOR_C])


def aggregate_c_submode_states(documents: list[dict]) -> dict:
    """Return two marginal frequency tables, never their sum or a top-level total."""
    totals = {"source_reconciliation": Counter(), "batch_decomposition": Counter()}
    for document in documents:
        states = c_submode_states(document["operator_inputs"][OPERATOR_C])
        for name, state in states.items():
            totals[name][state] += 1
    return {name: dict(sorted(counts.items())) for name, counts in totals.items()}


def part_a_report(root: Path) -> dict:
    verify_schema_lock(root)
    registry_path = root / "Data/M1_candidate_registry_53.csv"
    with registry_path.open(encoding="utf-8-sig", newline="") as handle:
        rows = list(csv.DictReader(handle))
    verify_pending_registry(rows)
    before = {p.name: sha256(p) for p in (root / "audits").glob("*.audit.json")}
    divergence = []
    for pmcid in ROUND2_IDS:
        path = root / f"audits/{pmcid}.audit.json"
        document = json.loads(path.read_text(encoding="utf-8"))
        operator_c = document["operator_inputs"][OPERATOR_C]
        states = c_submode_states(operator_c)
        expected = expected_round3_c_top_level(operator_c)
        divergence.append({
            "pmcid": pmcid, "source_file": path.relative_to(root).as_posix(),
            "source_pointer": "/operator_inputs/" + OPERATOR_C,
            "accepted_top_level": operator_c["execution_status"],
            "source_reconciliation": states["source_reconciliation"],
            "batch_decomposition": states["batch_decomposition"],
            "round3_policy_projection_only": expected,
            "differs_from_round3_policy": operator_c["execution_status"] != expected,
            "original_sha256": before[path.name], "original_audit_rewritten": False,
        })
    probe_path = root / "provenance/selection_history/full_probe_records.csv"
    with probe_path.open(encoding="utf-8-sig", newline="") as handle:
        probes = list(csv.DictReader(handle))
    sources = []
    for line, row in enumerate(probes, start=2):
        if row["pmcid"] not in ROUND3_EXPECTED:
            continue
        for source in json.loads(row["local_jats_sources"]):
            path = root / source["path"]
            present = path.is_file()
            sources.append({
                "pmcid": row["pmcid"], "path": source["path"],
                "expected_sha256": source["sha256"],
                "present_in_round2_release": present,
                "sha256_matches_if_present": sha256(path) == source["sha256"] if present else None,
                "source_location": f"provenance/selection_history/full_probe_records.csv; CSV data record {line - 1}; local_jats_sources",
                "scope_note": "Read-only inventory of accepted Round 2 release; missing here does not establish absence from frozen parent v2. Parent recovery is separate.",
            })
    after = {p.name: sha256(p) for p in (root / "audits").glob("*.audit.json")}
    if before != after:
        raise RuntimeError("Read-only policy inventory changed an audit")
    contracts = {
        "A": {"input_pointer": "/operator_inputs/operator_A_unpaired_margins/strata", "minimum": "Direct integer N, M, B for two groups in a shared cohort and endpoint scope; 0 <= M,B <= N; no pairing is invented.", "output_pointer": "/<PMCID>/operators/A"},
        "B": {"input_pointer": "/operator_inputs/operator_B_unlinked_failures", "minimum": "Direct known-failure total H and group-specific linked totals, successes and unlinked capacities. Unknown outcome is not known failure; no recipient-to-embryo conversion.", "output_pointer": "/<PMCID>/operators/B"},
        "C": {"input_pointer": "/operator_inputs/operator_C_batch_and_reconciliation/batches_and_strata", "minimum": "Direct group-by-batch binary endpoint integers with shared batch scope. Existing solver adapter requires an explicit H=0 complete-reported-table restriction; this is not an observed absence of missingness throughout the paper.", "output_pointer": "/<PMCID>/operators/C"},
        "D1": {"input_pointer": "/operator_inputs/operator_D_selection_and_missing_phenotype/D1_arms", "minimum": "Two complete direct integer numerator/denominator pairs, aligned units/cohort/endpoint, explicit intervention and control roles, positive-claim eligibility separately justified.", "output_pointer": "/<PMCID>/operators/D/D1"},
        "D2": {"input_pointer": "/operator_inputs/operator_D_selection_and_missing_phenotype/D2_counts", "minimum": "Direct S, F, measured-positive a, phenotype-unmeasured u, and explicit failure-phenotype measurement scope. No missing fields converted to observed zeros.", "output_pointer": "/<PMCID>/operators/D/D2"},
    }
    return {
        "scope": "Part A only; no new formal audits or source downloads performed by this policy inventory",
        "schema_sha256": SCHEMA_SHA256,
        "schema_unchanged": True,
        "accepted_audit_count": len(before),
        "accepted_audit_bytes_unchanged_by_inventory": before == after,
        "authorized_pending_ids_and_ranks": ROUND3_EXPECTED,
        "pending_registry_exact_match": True,
        "round3_c_policy": "Top-level ready iff batch_decomposition is ready; otherwise applicable_missing_inputs. Source reconciliation is always independently recorded.",
        "aggregation_policy": "Count source_reconciliation and batch_decomposition separately; never add top-level C ready across versions or sum the submode marginals.",
        "accepted_round2_top_level_divergence": divergence,
        "accepted_round2_policy_difference_count": sum(row["differs_from_round3_policy"] for row in divergence),
        "pending_jats_inventory_in_round2_release": sources,
        "pending_jats_present_in_round2_release": sum(row["present_in_round2_release"] for row in sources),
        "operator_ready_input_contracts": contracts,
        "solver_output_file": "reports/all_audits_solver_results.json",
        "solver_output_scope_note": "Keep solver outputs in the external result report; C does not permit new top-level solver-output keys in frozen Schema v2.0.0.",
        "gamma_scope_note": "Gamma sensitivity is defined for B/D selection mechanisms. Do not manufacture a Gamma scale for deterministic A overlap or C reconciliation/decomposition without an additional prespecified model.",
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--part-a-report", type=Path, default=Path("reports/part_a_c_state_policy.json"))
    args = parser.parse_args()
    report = part_a_report(args.root)
    destination = args.root / args.part_a_report
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"schema_unchanged": report["schema_unchanged"], "pending_scope_exact": True,
                      "accepted_round2_top_level_differences": report["accepted_round2_policy_difference_count"],
                      "pending_jats_present_in_round2_release": report["pending_jats_present_in_round2_release"]}))


if __name__ == "__main__":
    main()
