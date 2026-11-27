#!/usr/bin/env python3
"""Verify GENESIS Round 3 offline, then rebuild only inside a new user-selected copy.

The help and plan routes import only the standard library and write nothing.
The delivered directory is never used as a build directory. Network acquisition
scripts are deliberately absent from the execution plan.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import importlib.util
import json
import os
from pathlib import Path, PurePosixPath
import re
import shutil
import subprocess
import sys


SCHEMA_SHA256 = "19134a04c7f20f371a280ddf32b82a321701a0775ecc6860d0449d3bac313280"
BASELINE = "provenance/step4_baseline_data"
BASELINE_FILES = (
    "M1_candidate_registry_53.json", "M4_completed_audits_26.json",
    "M6_operator_C_submodes_26.json", "M2_body_table_screening_33.csv",
    "M2_body_table_screening_33.json", "M3_attachment_review_5.csv",
    "M4_body_admission_witnesses_23.csv", "M4_body_admission_witnesses_23.json",
    "M5_historical_inputs.csv", "M5_historical_inputs.json",
)
MODULES = ("numpy", "scipy", "requests", "openpyxl", "xlrd", "pypdf",
           "jsonschema", "lxml", "matplotlib", "PIL", "pytest", "pandas", "fitz")
CORE_RESULTS = (
    "reports/all_audits_solver_results.json",
    "reports/d1_benchmarks_exact_results.json",
    "reports/round1_9audits_solver_results.json",
    "reports/historical_5_cases_recalculation.json",
    "reports/historical_gamma_curves.json",
    "reports/corpus_summary_round3.json",
    "reports/integer_value_provenance.json",
)
OFFLINE_BOOTSTRAP = r'''
import runpy, socket, sys
from pathlib import Path
def blocked(*args, **kwargs):
    raise RuntimeError("Network access is disabled during offline reproduction")
socket.create_connection = blocked
socket.socket.connect = blocked
socket.socket.connect_ex = blocked
import requests
requests.sessions.Session.request = blocked
script = Path(sys.argv[1]).resolve()
sys.path.insert(0, str(script.parent))
sys.argv = [str(script), *sys.argv[2:]]
runpy.run_path(str(script), run_name="__main__")
'''


def digest(path: Path) -> str:
    hasher = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            hasher.update(chunk)
    return hasher.hexdigest()


def relative_file(root: Path, name: str) -> Path:
    pure = PurePosixPath(name)
    if not name or pure.is_absolute() or ".." in pure.parts or "\\" in name:
        raise ValueError(f"Invalid relative manifest path: {name!r}")
    target = root.joinpath(*pure.parts)
    if target.is_symlink() or not target.is_file() or not target.resolve().is_relative_to(root):
        raise ValueError(f"Missing or unsafe manifest member: {name}")
    return target


def check_records(root: Path, records: list[dict], path_key: str, size_key: str) -> dict:
    seen = set()
    failures = []
    for row in records:
        name = row[path_key]
        if name in seen:
            raise ValueError(f"Duplicate manifest entry: {name}")
        seen.add(name)
        expected = row["sha256"].lower()
        if not re.fullmatch(r"[0-9a-f]{64}", expected):
            raise ValueError(f"Invalid SHA-256 field: {name}")
        target = relative_file(root, name)
        if target.stat().st_size != int(row[size_key]) or digest(target) != expected:
            failures.append(name)
    if failures:
        raise ValueError("Hash/size verification failed: " + ", ".join(failures))
    return {"checked_files": len(seen), "mismatches": 0}


def verify_inputs(root: Path, manifest_name: str) -> dict:
    manifest = relative_file(root, manifest_name)
    with manifest.open(newline="", encoding="utf-8-sig") as handle:
        reader = csv.DictReader(handle)
        if not {"path", "sha256", "size_bytes"} <= set(reader.fieldnames or []):
            raise ValueError("Release manifest requires path, sha256 and size_bytes columns")
        records = list(reader)
    if not records:
        raise ValueError("Release manifest is empty")
    result = {"release_manifest": check_records(root, records, "path", "size_bytes")}
    manifest_paths = {row["path"] for row in records}
    required = ["audit_tools/audit_schema.json", "scripts/reproduce_all.py",
                "provenance/frozen_source_objects.json", "supplemental_fetch_manifest.csv",
                "GENESIS_Manuscript_Round3.md", "GENESIS_Manuscript_Round3.docx",
                "GENESIS_Manuscript_Round3.pdf", "reports/canonical_pdf_build.json"]
    required += [f"{BASELINE}/{name}" for name in BASELINE_FILES]
    for name in required:
        relative_file(root, name)
        if name not in manifest_paths:
            raise ValueError(f"Required input not covered by release manifest: {name}")
    if digest(root / "audit_tools/audit_schema.json") != SCHEMA_SHA256:
        raise ValueError("The frozen audit_schema.json v2.0.0 fingerprint differs")
    canonical = json.loads((root / "reports/canonical_pdf_build.json").read_text())
    if (canonical.get("docx_sha256") != digest(root / "GENESIS_Manuscript_Round3.docx") or
            canonical.get("pdf_sha256") != digest(root / "GENESIS_Manuscript_Round3.pdf")):
        raise ValueError("The delivered canonical PDF is not bound to the delivered Word source")
    result["canonical_pdf"] = {"pdf_sha256": canonical["pdf_sha256"],
                               "docx_sha256": canonical["docx_sha256"],
                               "binding_verified": True}
    audits = sorted((root / "audits").glob("*.audit.json"))
    if len(audits) != 53:
        raise ValueError(f"Expected 53 formal audits; found {len(audits)}")
    if any(p.relative_to(root).as_posix() not in manifest_paths for p in audits):
        raise ValueError("An audit JSON is absent from the release manifest")
    frozen = json.loads((root / "provenance/frozen_source_objects.json").read_text())
    result["frozen_source_objects"] = check_records(root, frozen, "path", "bytes")
    with (root / "supplemental_fetch_manifest.csv").open(newline="", encoding="utf-8-sig") as handle:
        supplemental = list(csv.DictReader(handle))
    # Different retrieval records may legitimately refer to the same hashed object.
    objects = {}
    for row in supplemental:
        key = row["relative_path"]
        if key in objects and any(str(objects[key][k]) != str(row[k]) for k in ("sha256", "bytes")):
            raise ValueError(f"Conflicting supplemental object metadata: {key}")
        objects[key] = row
    result["supplemental_objects"] = check_records(root, list(objects.values()), "relative_path", "bytes")
    registry = json.loads((root / "Data/M1_candidate_registry_53.json").read_text())
    if len(registry) != 53 or any(row.get("formal_audit_status") != "completed" for row in registry):
        raise ValueError("The 53-candidate registry is not fully audited")
    result.update(schema_sha256=SCHEMA_SHA256, audit_count=len(audits), completed=53, pending=0, all_passed=True)
    return result


def steps(docx: bool = False) -> list[tuple[str, list[str]]]:
    ordered = [
        ("01_frozen_preservation", ["scripts/verify_round3_preservation.py", "--root", "."]),
        ("02_offline_pytest", ["scripts/run_offline_tests.py", "--root", "."]),
        ("03_source_replay_53", ["scripts/offline_replay.py", "--root", ".", "--scope", "all", "--report", "reports/offline_replay_all.json"]),
        ("04_independent_source_replay_53", ["scripts/review_round3_sources.py", "--root", ".", "--scope", "all", "--report", "reports/independent_source_replay_all.json"]),
        ("05_solver_recalculation", ["scripts/recompute_solver_results.py", "--root", "."]),
        ("06_effective_external_scope", ["scripts/evaluate_round3_effective_external.py", "--root", "."]),
        ("07_nonexecution_ledger", ["scripts/build_nonexecution_ledger.py", "--root", "."]),
        ("08_corpus_aggregation", ["scripts/aggregate_round3.py", "--root", ".", "--baseline-data", BASELINE]),
        ("09_integer_provenance", ["scripts/report_integer_provenance.py", "--root", "."]),
        ("10_report_rendering", ["scripts/render_reports.py", "--root", "."]),
        ("11_blind_coding_templates", ["scripts/build_blind_coding_package.py", "--root", "."]),
        ("12_adjudication_workbench", ["scripts/build_adjudication_workbench.py", "--root", "."]),
        ("13_part_c_validation", ["scripts/validate_round3_part_c.py", "--root", "."]),
        ("14_figure_build", ["scripts/make_round2_figures.py", "--source-root", ".", "--output-dir", "reproduction/figures_first"]),
        ("15_figure_repeat", ["scripts/make_round2_figures.py", "--source-root", ".", "--output-dir", "reproduction/figures_repeat"]),
        ("16_figure_verification", ["scripts/verify_round2_figures.py", "--root", ".", "--repeat-dir", "reproduction/figures_repeat", "--report", "reports/figures_reproducibility.json"]),
        ("17_manuscript_markdown", ["scripts/render_manuscript.py", "--root", "."]),
    ]
    if docx:
        ordered.append(("18_editable_docx", ["scripts/build_document.py", "--root", ".", "--docx-only"]))
    return ordered


def protected_files(root: Path) -> dict[str, str]:
    paths = set()
    for folder in ("audits", "downloads_run", "downloads_full", "supplemental_fetched_objects", "provenance", "standards"):
        paths.update(p for p in (root / folder).rglob("*") if p.is_file())
    paths.update([root / "audit_tools/audit_schema.json", root / "supplemental_fetch_manifest.csv"])
    return {p.relative_to(root).as_posix(): digest(p) for p in sorted(paths)}


def snapshot(root: Path, names: list[str]) -> dict[str, str]:
    return {name: digest(root / name) for name in names if (root / name).is_file()}


def write_json(path: Path, value: dict) -> None:
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def run_step(root: Path, source: Path, label: str, args: list[str], env: dict) -> dict:
    print(f"[{label}] Running offline", flush=True)
    process = subprocess.run([sys.executable, "-B", "-c", OFFLINE_BOOTSTRAP, *args], cwd=root,
                             env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    log = process.stdout
    for path, token in ((root, "<reproduction-copy>"), (source, "<delivered-release>"),
                        (Path(sys.prefix), "<python-environment>")):
        log = log.replace(str(path), token)
    logfile = root / "reproduction" / f"{label}.log"
    logfile.write_text(log, encoding="utf-8")
    if label == "02_offline_pytest" and process.returncode == 0:
        # The manuscript renderer reads the test count from this canonical log.
        (root / "reports/pytest_final.log").write_text(log, encoding="utf-8")
    return {"step": label, "command": ["python", *args], "exit_code": process.returncode,
            "log": logfile.relative_to(root).as_posix(),
            "log_normalization": "Only local directory prefixes are replaced; numerical output is retained."}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-root", type=Path, default=Path(__file__).resolve().parents[1], help="Read-only delivered release directory")
    parser.add_argument("--destination", type=Path, help="New directory, outside the delivered release; must not exist")
    parser.add_argument("--manifest", default="release_files_sha256.csv", help="Relative release-manifest filename")
    parser.add_argument("--plan", action="store_true", help="Print commands without reads, copies, downloads or builds")
    parser.add_argument("--check-only", action="store_true", help="Read-only hash/source checks; no files are written")
    parser.add_argument("--docx", action="store_true", help="Also rebuild DOCX; requires installed pandoc and python-docx")
    parser.add_argument("--rerun-benchmark", action="store_true", help="Write a separate new timing record; never replace the archived benchmark or Figure 5 inputs")
    parser.add_argument("--require-published-byte-match", action="store_true", help="Also fail if regenerated figures/Markdown differ byte-for-byte from delivered versions")
    args = parser.parse_args()
    plan = [{"step": label, "command": ["python", *command]} for label, command in steps(args.docx)]
    if args.plan:
        print(json.dumps({"first_step": "Read-only release/source/schema hash validation", "new_copy_required": True,
                          "steps": plan, "network_acquisition": False,
                          "benchmark_rerun": "separate optional record; archived timing is retained"}, indent=2))
        return 0
    source = args.source_root.resolve()
    if args.check_only:
        print(json.dumps(verify_inputs(source, args.manifest), indent=2))
        return 0
    if args.destination is None:
        parser.error("--destination is required for reproduction; the release is never rebuilt in place")
    destination = args.destination.resolve()
    if destination.exists() or destination == source or destination.is_relative_to(source) or source.is_relative_to(destination):
        parser.error("--destination must be a nonexistent directory outside the source tree and its ancestors")
    missing = [name for name in MODULES if importlib.util.find_spec(name) is None]
    if args.docx and importlib.util.find_spec("docx") is None:
        missing.append("python-docx")
    if missing:
        parser.error("Install the recorded dependencies before offline execution: " + ", ".join(missing))
    if args.docx and shutil.which("pandoc") is None:
        parser.error("--docx requires the external pandoc executable; omit --docx for Markdown-only reproduction")
    initial = verify_inputs(source, args.manifest)
    shutil.copytree(source, destination, ignore=shutil.ignore_patterns("__pycache__", "*.pyc", ".pytest_cache", "*.part", ".DS_Store"))
    initial_copy = verify_inputs(destination, args.manifest)
    runtime = destination / "reproduction"
    if runtime.exists():
        raise ValueError("The delivered tree already contains a reproduction directory; use an original release")
    runtime.mkdir()
    protected_before = protected_files(destination)
    published_names = [p.relative_to(destination).as_posix() for p in (destination / "Figures").glob("*") if p.is_file()]
    published_names += ["GENESIS_Manuscript_Round3.md", "GENESIS_Manuscript_Round3.pdf"]
    if args.docx:
        published_names.append("GENESIS_Manuscript_Round3.docx")
    expected_artifacts = snapshot(destination, published_names)
    expected_core = snapshot(destination, list(CORE_RESULTS))
    if len(expected_core) != len(CORE_RESULTS):
        raise ValueError("One or more archived core result files are missing")
    receipt = {"status": "running", "source_hash_checks": initial, "copy_hash_checks": initial_copy,
               "network_policy": "Python socket connections and requests HTTP disabled in every script process; no acquisition script invoked.",
               "source_date_epoch": "0", "steps": [], "original_release_modified": False,
               "benchmark_policy": "Archived timing retained; optional rerun is a separate record.",
               "pdf_policy": "The single delivered canonical PDF is hash-verified and preserved. Optional DOCX rebuilding does not re-render or replace that PDF; a new renderer build is a separate versioned author action."}
    env = dict(os.environ)
    env.update(SOURCE_DATE_EPOCH="0", PYTHONDONTWRITEBYTECODE="1", PYTHONHASHSEED="0",
               PYTEST_DISABLE_PLUGIN_AUTOLOAD="1", MPLCONFIGDIR=str(runtime / "matplotlib_cache"))
    env["PYTHONPATH"] = os.pathsep.join([str(destination / "embryo_piaudit/src"), str(destination / "audit_tools")])
    failed = False
    try:
        for label, command in steps(args.docx):
            if label == "16_figure_verification":
                # Only the new copy is changed; preserve its delivered figures too.
                (destination / "Figures").rename(runtime / "delivered_Figures")
                (runtime / "figures_first").rename(destination / "Figures")
            record = run_step(destination, source, label, command, env)
            receipt["steps"].append(record)
            if record["exit_code"] != 0:
                failed = True
                receipt["failed_step"] = label
                break
            if label == "16_figure_verification":
                # Do not claim that this automated entry point inspected images.
                figure_report = destination / "reports/figures_reproducibility.json"
                verification = json.loads(figure_report.read_text())
                verification["inherited_release_visual_review_statement"] = verification.get("visual_review_scope")
                verification["visual_review_scope"] = "This reproduction run verifies artifact bytes and source contracts; no new visual page or figure inspection was performed."
                write_json(figure_report, verification)
        if not failed and args.rerun_benchmark:
            record = run_step(destination, source, "19_optional_timing_rerun", ["scripts/benchmark_operator_c.py", "--destination", "reproduction/operator_c_benchmark_rerun.json"], env)
            receipt["steps"].append(record)
            failed = record["exit_code"] != 0
        protected_after = protected_files(destination)
        receipt["protected_input_bytes_unchanged"] = protected_before == protected_after
        receipt["core_result_comparisons"] = [{"path": name, "delivered_sha256": expected,
            "reproduced_sha256": digest(destination / name), "identical": digest(destination / name) == expected}
            for name, expected in expected_core.items()]
        receipt["artifact_comparisons"] = [{"path": name, "delivered_sha256": expected,
            "reproduced_sha256": digest(destination / name) if (destination / name).is_file() else None,
            "identical": (destination / name).is_file() and digest(destination / name) == expected}
            for name, expected in expected_artifacts.items()]
        receipt["published_artifacts_byte_identical"] = all(x["identical"] for x in receipt["artifact_comparisons"])
        receipt["source_reverified_after_execution"] = verify_inputs(source, args.manifest)
        failed = failed or not receipt["protected_input_bytes_unchanged"] or not all(x["identical"] for x in receipt["core_result_comparisons"])
        if args.require_published_byte_match:
            failed = failed or not receipt["published_artifacts_byte_identical"]
        receipt["status"] = "failed" if failed else "passed"
    except Exception as error:
        receipt.update(status="failed", error_type=type(error).__name__, error=str(error).replace(str(destination), "<reproduction-copy>").replace(str(source), "<delivered-release>"))
        failed = True
    write_json(runtime / "reproduction_receipt.json", receipt)
    print(json.dumps({"status": receipt["status"], "receipt": "reproduction/reproduction_receipt.json",
                      "completed_steps": len(receipt["steps"]),
                      "published_artifacts_byte_identical": receipt.get("published_artifacts_byte_identical")}, indent=2))
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
