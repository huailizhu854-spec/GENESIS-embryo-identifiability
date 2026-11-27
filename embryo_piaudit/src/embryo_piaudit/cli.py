"""Command-line interface for embryo_piaudit."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Sequence

from . import __version__
from .audit_runner import evaluate_audit_file
from .historical_recalc import (
    recalculate_ajduk_and_yanez_d1,
    recalculate_currie_from_xlsx,
    recalculate_mashiko_from_xlsx,
    recalculate_shibasaki_from_xlsx,
)
from .operator_d import solve_operator_d1


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="embryo-piaudit",
        description=(
            "Exact rational partial-identification audit solver for embryo development "
            "and transfer studies (GENESIS framework)."
        ),
    )
    parser.add_argument(
        "--version", action="version", version=f"%(prog)s {__version__}"
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_audit = sub.add_parser(
        "run-audit", help="Execute all ready operators in one or more .audit.json files"
    )
    p_audit.add_argument("audit_files", nargs="+", help="Path(s) to .audit.json files")
    p_audit.add_argument("--output", "-o", help="Optional JSON output path")

    p_d1 = sub.add_parser(
        "run-d1", help="Compute exact D1 masking thresholds (kappa_id, kappa_link) from arm counts"
    )
    p_d1.add_argument("--y1", type=int, required=True, help="Intervention arm successes")
    p_d1.add_argument("--n1", type=int, required=True, help="Intervention arm total")
    p_d1.add_argument("--y0", type=int, required=True, help="Control arm successes")
    p_d1.add_argument("--n0", type=int, required=True, help="Control arm total")

    p_hist = sub.add_parser(
        "recalc-historical",
        help="Recalculate 3 XLSX-based studies and verify 2 PDF row-level transcriptions",
    )
    p_hist.add_argument("--shibasaki-xlsx", required=True, help="Path to Shibasaki MOESM3 XLSX")
    p_hist.add_argument("--mashiko-xlsx", required=True, help="Path to Mashiko MOESM6 XLSX")
    p_hist.add_argument("--currie-xlsx", required=True, help="Path to Currie MOESM17 XLSX")
    p_hist.add_argument("--output", "-o", help="Optional JSON output path")

    return parser


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.command == "run-audit":
        results = [evaluate_audit_file(f) for f in args.audit_files]
        payload = results[0] if len(results) == 1 else results
        text = json.dumps(payload, indent=2, ensure_ascii=False)
        if args.output:
            Path(args.output).write_text(text + "\n", encoding="utf-8")
        else:
            sys.stdout.write(text + "\n")
        return 0

    if args.command == "run-d1":
        res = solve_operator_d1(n1=args.n1, y1=args.y1, n0=args.n0, y0=args.y0)
        sys.stdout.write(json.dumps(res.to_dict(), indent=2, ensure_ascii=False) + "\n")
        return 0

    if args.command == "recalc-historical":
        payload = {
            "case_1_shibasaki_operator_A": recalculate_shibasaki_from_xlsx(args.shibasaki_xlsx),
            "cases_2_3_mashiko_operators_B_C": recalculate_mashiko_from_xlsx(args.mashiko_xlsx),
            "case_4_ajduk_yanez_operator_D1": recalculate_ajduk_and_yanez_d1(),
            "case_5_currie_operator_D2": recalculate_currie_from_xlsx(args.currie_xlsx),
        }
        text = json.dumps(payload, indent=2, ensure_ascii=False)
        if args.output:
            Path(args.output).write_text(text + "\n", encoding="utf-8")
        else:
            sys.stdout.write(text + "\n")
        return 0

    return 1


if __name__ == "__main__":
    raise SystemExit(main())
