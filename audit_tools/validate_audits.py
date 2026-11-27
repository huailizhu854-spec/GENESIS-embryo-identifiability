#!/usr/bin/env python3
"""Offline JSON Schema v2.0.0 and full source-replay validator for GENESIS audits."""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path
from typing import Any

from jsonschema import Draft202012Validator

sys.path.insert(0, str(Path(__file__).resolve().parent))
from source_evidence import node_text, norm, pointer, read_xml, replay_count, source_excerpt

EXPECTED_SCHEMA_SHA256 = (
    "19134a04c7f20f371a280ddf32b82a321701a0775ecc6860d0449d3bac313280"
)


def _collect_anchored_nodes(obj: Any, path: str = "") -> list[tuple[str, dict[str, Any]]]:
    """Recursively find all dicts containing both 'verbatim_anchor' and 'source_evidence'."""
    found: list[tuple[str, dict[str, Any]]] = []
    if isinstance(obj, dict):
        if "verbatim_anchor" in obj and "source_evidence" in obj:
            found.append((path or "/", obj))
        for k, v in obj.items():
            found.extend(_collect_anchored_nodes(v, f"{path}/{k}"))
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            found.extend(_collect_anchored_nodes(v, f"{path}/{i}"))
    return found


def _collect_required_integer_pointers(doc: dict[str, Any]) -> list[str]:
    """Collect JSON Pointers of all non-null observed integer count inputs requiring count_evidence."""
    ptrs: list[str] = []
    meta = doc.get("metadata", {})
    if isinstance(meta.get("body_table_admission"), dict):
        bta = meta["body_table_admission"]
        for k in ("n_total", "y_success"):
            if bta.get(k) is not None:
                ptrs.append(f"/metadata/body_table_admission/{k}")

    op = doc.get("operator_inputs", {})
    op_a = op.get("operator_A_unpaired_margins", {})
    for i, st in enumerate(op_a.get("strata", [])):
        for k in ("N", "M", "B"):
            if st.get(k) is not None:
                ptrs.append(f"/operator_inputs/operator_A_unpaired_margins/strata/{i}/{k}")

    op_b = op.get("operator_B_unlinked_failures", {})
    if op_b.get("H_unlinked_known_failures") is not None:
        ptrs.append("/operator_inputs/operator_B_unlinked_failures/H_unlinked_known_failures")
    for i, grp in enumerate(op_b.get("groups", [])):
        for k in ("l_linked", "y_success", "c_unlinked_capacity"):
            if grp.get(k) is not None:
                ptrs.append(f"/operator_inputs/operator_B_unlinked_failures/groups/{i}/{k}")

    op_c = op.get("operator_C_batch_and_reconciliation", {})
    for i, row in enumerate(op_c.get("batches_and_strata", [])):
        if isinstance(row, dict):
            for k in ("l0", "y0", "c0", "l1", "y1", "c1", "l_linked", "y_success", "d_capacity"):
                if isinstance(row.get(k), int) and not isinstance(row.get(k), bool):
                    ptrs.append(
                        f"/operator_inputs/operator_C_batch_and_reconciliation/batches_and_strata/{i}/{k}"
                    )

    op_d = op.get("operator_D_selection_and_missing_phenotype", {})
    for i, arm in enumerate(op_d.get("D1_arms", [])):
        for k in ("n_total", "y_success"):
            if arm.get(k) is not None:
                ptrs.append(
                    f"/operator_inputs/operator_D_selection_and_missing_phenotype/D1_arms/{i}/{k}"
                )
    d2 = op_d.get("D2_counts", {})
    if isinstance(d2, dict):
        for k in ("S_pos", "F_neg", "a_known_pheno_pos_in_S", "u_unknown_in_S"):
            if d2.get(k) is not None:
                ptrs.append(
                    f"/operator_inputs/operator_D_selection_and_missing_phenotype/D2_counts/{k}"
                )
        known_f = d2.get("known_in_F")
        if isinstance(known_f, dict):
            for k in ("known_pheno_pos_in_F", "known_pheno_neg_in_F"):
                if isinstance(known_f.get(k), int) and not isinstance(known_f.get(k), bool):
                    ptrs.append(
                        f"/operator_inputs/operator_D_selection_and_missing_phenotype/D2_counts/known_in_F/{k}"
                    )

    ms = doc.get("missingness_states", {})
    for sname, sdict in ms.items():
        if isinstance(sdict, dict) and sdict.get("count") is not None:
            ptrs.append(f"/missingness_states/{sname}/count")

    return ptrs


def validate_single_audit(
    audit_path: str | Path,
    schema_path: str | Path,
    source_root: str | Path,
    *,
    enforce_frozen_schema_sha: bool = True,
) -> dict[str, Any]:
    """Validate one .audit.json against schema v2.0.0 and replay every quote, hash, and count."""
    a_path = Path(audit_path)
    s_path = Path(schema_path)
    root = Path(source_root)

    checks: list[dict[str, Any]] = []

    def add_check(name: str, passed: bool, detail: Any = None) -> None:
        rec: dict[str, Any] = {"check": name, "passed": bool(passed)}
        if detail is not None:
            rec["detail"] = detail
        checks.append(rec)

    schema_bytes = s_path.read_bytes()
    schema_sha = hashlib.sha256(schema_bytes).hexdigest()
    if enforce_frozen_schema_sha:
        add_check(
            "frozen_schema_sha256",
            schema_sha == EXPECTED_SCHEMA_SHA256,
            {"actual": schema_sha, "expected": EXPECTED_SCHEMA_SHA256},
        )

    schema = json.loads(schema_bytes.decode("utf-8"))
    doc = json.loads(a_path.read_text(encoding="utf-8"))

    # 1. JSON Schema Draft 2020-12 validation
    validator = Draft202012Validator(schema)
    schema_errors = sorted(validator.iter_errors(doc), key=lambda e: list(e.absolute_path))
    add_check(
        "json_schema_v2_valid",
        len(schema_errors) == 0,
        [f"{'/'.join(map(str, e.absolute_path))}: {e.message}" for e in schema_errors[:10]]
        if schema_errors
        else None,
    )

    meta = doc.get("metadata", {})
    pmcid = meta.get("pmcid")
    paper_id = doc.get("paper_id", "")

    # 2. Source files existence, SHA-256, and JATS identity
    source_files = meta.get("source_files", [])
    declared_paths = {sf.get("path") for sf in source_files if sf.get("path")}
    add_check("source_files_nonempty", len(declared_paths) > 0)

    for idx, sf in enumerate(source_files):
        rel = sf.get("path", "")
        full = root / rel
        exists = full.is_file()
        actual_sha = hashlib.sha256(full.read_bytes()).hexdigest() if exists else None
        add_check(
            f"source_file_sha256[{idx}]",
            exists and actual_sha == sf.get("sha256"),
            {"path": rel, "expected": sf.get("sha256"), "actual": actual_sha},
        )
        if exists and full.suffix.lower() == ".xml":
            xml_root = read_xml(full)
            ids = {
                node.get("pub-id-type"): node_text(node).strip()
                for node in xml_root.findall("./front/article-meta/article-id")
            }
            xml_pmc = ids.get("pmcid") or ids.get("pmc")
            if xml_pmc and not xml_pmc.startswith("PMC"):
                xml_pmc = f"PMC{xml_pmc}"
            xml_doi = ids.get("doi", "")
            add_check(
                f"jats_paper_identity[{idx}]",
                (pmcid is None or xml_pmc == pmcid)
                and xml_doi.lower() == paper_id.lower(),
                {"xml_pmcid": xml_pmc, "xml_doi": xml_doi, "audit_pmcid": pmcid, "paper_id": paper_id},
            )

    # 3. Replay all verbatim_anchor + source_evidence pairs
    anchored_nodes = _collect_anchored_nodes(doc)
    add_check("anchored_evidence_present", len(anchored_nodes) >= 18)
    for ptr_path, node in anchored_nodes:
        se = node["source_evidence"]
        anchor = node["verbatim_anchor"]
        in_declared = se.get("source_path") in declared_paths
        try:
            excerpt = source_excerpt(se, root)
            # v2 serialised spreadsheet cell separators as ' | ', whereas
            # Round 1 used tabs. Only presentation delimiters are normalised;
            # cell locations, literal values and source hashes stay unchanged.
            anchor_compare, excerpt_compare = anchor, excerpt
            if se.get('format') in ('xlsx', 'csv'):
                anchor_compare = anchor_compare.replace(' | ', ' ')
                excerpt_compare = excerpt_compare.replace(' | ', ' ')
            substr_ok = norm(anchor_compare) in norm(excerpt_compare)
            if not substr_ok and se.get('format') == 'xlsx':
                formula_excerpt = source_excerpt(se, root, formula_view=True)
                substr_ok = norm(anchor_compare) in norm(formula_excerpt.replace(' | ', ' '))
            word_count = len(anchor.split())
            words_ok = 1 <= word_count <= 25
            add_check(
                f"anchor_replay:{ptr_path}",
                in_declared and substr_ok and words_ok,
                None
                if (in_declared and substr_ok and words_ok)
                else {
                    "in_declared": in_declared,
                    "substr_ok": substr_ok,
                    "word_count": word_count,
                    "anchor": anchor,
                    "excerpt_head": norm(excerpt)[:160],
                },
            )
        except Exception as exc:
            add_check(f"anchor_replay:{ptr_path}", False, str(exc))

    # 4. Replay all count_evidence entries and check pointer coverage
    import re as _re

    count_ev_list = doc.get("count_evidence", [])
    mapped_fields: set[str] = set()
    for idx, ce in enumerate(count_ev_list):
        field = ce.get("field", "")
        mapped_fields.add(field)
        in_declared = ce.get("source_path") in declared_paths
        no_pct = ce.get("derived_from_pct") is not True
        try:
            target_val = pointer(doc, field)
            replayed_val = replay_count(ce, root)
            exact_int = (
                isinstance(target_val, int)
                and not isinstance(target_val, bool)
                and isinstance(replayed_val, int)
                and not isinstance(replayed_val, bool)
                and target_val == replayed_val
            )
            token_clean = True
            if ce.get("mode") == "literal_regex":
                ex = source_excerpt(ce, root)
                m = list(_re.finditer(ce["pattern"], ex, flags=_re.MULTILINE))[0]
                s_i, e_i = m.span(ce["group"])
                before, after = ex[:s_i], ex[e_i:]
                pct_tok = bool(_re.match(r"(?:\.0+)?\s*%", after))
                dec_trunc = bool(_re.match(r"\.\d", after)) and not bool(_re.match(r"\.0+(?:\D|$)", after))
                int_dig = bool(_re.search(r"(?:[\d.]|\d,)$", before)) or bool(_re.match(r"(?:\d|,\d)", after))
                token_clean = not (pct_tok or dec_trunc or int_dig)
            add_check(
                f"count_replay[{idx}]:{field}",
                in_declared and no_pct and exact_int and token_clean,
                {
                    "replayed": replayed_val,
                    "target": target_val,
                    "mode": ce.get("mode"),
                    "token_clean": token_clean,
                    "source_path": ce.get("source_path"),
                },
            )
        except Exception as exc:
            add_check(f"count_replay[{idx}]:{field}", False, str(exc))

    req_ptrs = _collect_required_integer_pointers(doc)
    missing_ptrs = [p for p in req_ptrs if p not in mapped_fields]
    add_check(
        "all_operator_and_missingness_counts_mapped",
        len(missing_ptrs) == 0,
        {"missing_pointers": missing_ptrs} if missing_ptrs else {"mapped_count": len(count_ev_list)},
    )

    # 5. Sandbox path hygiene check
    raw_json = a_path.read_text(encoding="utf-8")
    forbidden_tokens = tuple(
        "/" + seg + "/" for seg in ("workspace", "mnt", "home", "Users", "root")
    ) + tuple(seg + "/" for seg in ("upload", "output"))
    leaked = [tok for tok in forbidden_tokens if tok in raw_json]
    add_check("zero_sandbox_path_leakage", len(leaked) == 0, leaked if leaked else None)

    errors = [c for c in checks if not c["passed"]]
    return {
        "audit_file": a_path.name,
        "pmcid": pmcid,
        "paper_id": paper_id,
        "evidence_channel": meta.get("evidence_channel"),
        "passed": len(errors) == 0,
        "n_checks": len(checks),
        "n_passed": len(checks) - len(errors),
        "n_failed": len(errors),
        "n_anchored_quotes_replayed": len(anchored_nodes),
        "n_count_evidence_replayed": len(count_ev_list),
        "errors": errors,
    }


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Validate GENESIS .audit.json files against schema v2.0.0 and offline source replay."
    )
    parser.add_argument("--schema", required=True, help="Path to audit_schema.json v2.0.0")
    parser.add_argument("--source-root", required=True, help="Root containing downloads_full/objects/")
    parser.add_argument("--output", "-o", help="Optional JSON report path")
    parser.add_argument("audits", nargs="+", help="One or more .audit.json files")
    args = parser.parse_args()

    results = [
        validate_single_audit(a, args.schema, args.source_root) for a in args.audits
    ]
    all_passed = all(r["passed"] for r in results)
    summary = {
        "all_passed": all_passed,
        "n_audits": len(results),
        "total_checks": sum(r["n_checks"] for r in results),
        "total_passed": sum(r["n_passed"] for r in results),
        "total_failed": sum(r["n_failed"] for r in results),
        "total_count_evidence": sum(r["n_count_evidence_replayed"] for r in results),
        "results": results,
    }
    text = json.dumps(summary, indent=2, ensure_ascii=False)
    if args.output:
        Path(args.output).write_text(text + "\n", encoding="utf-8")
    else:
        sys.stdout.write(text + "\n")
    return 0 if all_passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
