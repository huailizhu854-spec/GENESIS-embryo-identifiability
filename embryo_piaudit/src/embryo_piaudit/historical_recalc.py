"""Historical recalculation with explicit, heterogeneous source-ingestion modes.

Shibasaki, Mashiko and Currie use a stdlib XLSX parser.  Ajduk and Yanez use
the literal, row-level PDF transcriptions below; this module does not parse
their PDFs.  Recomputing an estimand from those rows verifies the arithmetic,
not the accuracy or completeness of the PDF transcription itself.
"""

from __future__ import annotations

import hashlib
import re
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path
from typing import Any

from .operator_a import StratumA, solve_operator_a_loeo
from .operator_b import GroupB, compute_subtotal_recovery_profile, solve_operator_b
from .operator_c import (
    BatchRecordC,
    KitagawaScenario,
    StratumC,
    reconcile_count_pairs,
    solve_batch_omission,
    solve_kitagawa_decomposition,
)
from .operator_d import solve_operator_d1, solve_operator_d2

_NS_MAIN = "http://schemas.openxmlformats.org/spreadsheetml/2006/main"
_NS_REL = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
_NS_PKG_REL = "http://schemas.openxmlformats.org/package/2006/relationships"


def _col_letters_to_idx(letters: str) -> int:
    idx = 0
    for ch in letters:
        idx = idx * 26 + (ord(ch) - ord("A") + 1)
    return idx


def read_xlsx_sheets_stdlib(xlsx_path: str | Path) -> dict[str, dict[tuple[int, int], Any]]:
    """Read an .xlsx workbook into {(row_1based, col_1based): value} dicts using pure stdlib."""
    p = Path(xlsx_path)
    with zipfile.ZipFile(p, "r") as zf:
        shared_strings: list[str] = []
        if "xl/sharedStrings.xml" in zf.namelist():
            ss_root = ET.fromstring(zf.read("xl/sharedStrings.xml"))
            for si in ss_root.findall(f"{{{_NS_MAIN}}}si"):
                texts = [t.text or "" for t in si.iter(f"{{{_NS_MAIN}}}t")]
                shared_strings.append("".join(texts))

        wb_root = ET.fromstring(zf.read("xl/workbook.xml"))
        rels_root = ET.fromstring(zf.read("xl/_rels/workbook.xml.rels"))
        rel_map: dict[str, str] = {}
        for rel in rels_root.findall(f"{{{_NS_PKG_REL}}}Relationship"):
            rid = rel.attrib["Id"]
            target = rel.attrib["Target"].lstrip("/")
            if not target.startswith("xl/"):
                target = f"xl/{target}"
            rel_map[rid] = target

        sheets: dict[str, dict[tuple[int, int], Any]] = {}
        for sh in wb_root.findall(f".//{{{_NS_MAIN}}}sheet"):
            name = sh.attrib["name"]
            rid = sh.attrib[f"{{{_NS_REL}}}id"]
            ws_xml = ET.fromstring(zf.read(rel_map[rid]))
            cells: dict[tuple[int, int], Any] = {}
            for c_el in ws_xml.findall(f".//{{{_NS_MAIN}}}c"):
                ref = c_el.attrib.get("r", "")
                m = re.match(r"^([A-Z]+)([0-9]+)$", ref)
                if not m:
                    continue
                col_i = _col_letters_to_idx(m.group(1))
                row_i = int(m.group(2))
                c_type = c_el.attrib.get("t", "")
                v_el = c_el.find(f"{{{_NS_MAIN}}}v")
                if c_type == "inlineStr":
                    is_el = c_el.find(f"{{{_NS_MAIN}}}is")
                    val: Any = (
                        "".join(t.text or "" for t in is_el.iter(f"{{{_NS_MAIN}}}t"))
                        if is_el is not None
                        else None
                    )
                elif v_el is None or v_el.text is None:
                    val = None
                elif c_type == "s":
                    val = shared_strings[int(v_el.text)]
                elif c_type == "e":
                    val = v_el.text
                elif c_type == "b":
                    val = bool(int(v_el.text))
                else:
                    raw_txt = v_el.text.strip()
                    try:
                        f_val = float(raw_txt)
                        i_val = int(round(f_val))
                        if abs(f_val - i_val) < 1e-12 and "." not in raw_txt and "e" not in raw_txt.lower():
                            val = i_val
                        elif abs(f_val - i_val) == 0.0 and raw_txt.endswith(".0"):
                            val = i_val
                        else:
                            val = f_val
                    except ValueError:
                        val = raw_txt
                cells[(row_i, col_i)] = val
            sheets[name] = cells
        return sheets


def _direct_count_cell(ws: dict[tuple[int, int], Any], row: int, col: int) -> int:
    """Require a present, nonnegative integer count; absence never implies zero."""
    value = ws.get((row, col))
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        raise ValueError(
            f"Required count cell (row={row}, column={col}) is absent or not a nonnegative integer: {value!r}"
        )
    return value


def recalculate_shibasaki_from_xlsx(xlsx_path: str | Path) -> dict[str, Any]:
    """Recalculate Historical Case 1 (Shibasaki 2025, Operator A) directly from Fig2d XLSX."""
    p = Path(xlsx_path)
    sha = hashlib.sha256(p.read_bytes()).hexdigest()
    sheets = read_xlsx_sheets_stdlib(p)
    ws = sheets["Fig2d"]

    # Four disjoint blocks of 24 experiments in Fig2d:
    # Rows 6..29: visible subtype 1 (1 MN)
    # Rows 37..60: visible subtype 2 (2 MNs)
    # Rows 68..91: visible subtype 3 (>=3 MNs)
    # Rows 96..119: none-visible (0 MN)
    blocks = [
        ("visible_1MN", "1", 6),
        ("visible_2MN", "1", 37),
        ("visible_3plusMN", "1", 68),
        ("none_visible", "0", 96),
    ]
    strata: list[StratumA] = []
    for subtype_label, grp, start_row in blocks:
        for idx in range(24):
            r = start_row + idx
            exp_id = f"exp_{idx + 1:02d}"
            N_val = _direct_count_cell(ws, r, 3)
            M_val = _direct_count_cell(ws, r, 6)
            B_val = _direct_count_cell(ws, r, 8)
            strata.append(
                StratumA(
                    stratum_id=f"{exp_id}_{subtype_label}",
                    group=grp,
                    N=N_val,
                    M=M_val,
                    B=B_val,
                    experiment_id=exp_id,
                    subtype_id=subtype_label,
                )
            )

    res = solve_operator_a_loeo(strata, digits=2)
    res["source_provenance"] = {
        "study": "Shibasaki et al. 2025 (PMC11718296)",
        "ingestion_mode": "direct_xlsx_parsing",
        "source_file_read_this_run": True,
        "worksheet": "Fig2d",
        "count_cell_ranges": ["C6:C29,F6:F29,H6:H29", "C37:C60,F37:F60,H37:H60", "C68:C91,F68:F91,H68:H91", "C96:C119,F96:F119,H96:H119"],
        "sha256": sha,
    }
    return res


def recalculate_mashiko_from_xlsx(
    xlsx_path: str | Path, xml_path: str | Path | None = None
) -> dict[str, Any]:
    """Recalculate Historical Cases 2 & 3 (Mashiko 2020, Operators B & C) from S1 XLSX."""
    p = Path(xlsx_path)
    sha = hashlib.sha256(p.read_bytes()).hexdigest()
    sheets = read_xlsx_sheets_stdlib(p)
    ws = sheets["Sheet1"]

    # Parse all recorded ICR blastocysts (col 1 == 'ICR', col 3 == 1)
    max_row = max(r for (r, _) in ws.keys())
    g4_groups = {
        "M1_2": {"l": 0, "y": 0, "c": 0},
        "M3": {"l": 0, "y": 0, "c": 0},
        "Other": {"l": 0, "y": 0, "c": 0},
    }
    date_order = ["20180720", "20180813", "20180820", "20180910"]
    batch_stats = {d: {"period": 0 if d in ("20180720", "20180813") else 1, "l": 0, "y": 0, "c": 0} for d in date_order}
    period_grade = {(q, k): {"l": 0, "y": 0, "c": 0} for q in (0, 1) for k in (1, 2, 3, 4)}
    max_grade_linked = {k: {"y": 0, "l": 0} for k in (1, 2, 3, 4)}
    m2_grade_linked = {k: {"y": 0, "l": 0} for k in (1, 2, 3, 4)}

    n_blastocysts = 0
    for r in range(4, max_row + 1):
        if ws.get((r, 1)) != "ICR" or ws.get((r, 3)) != 1:
            continue
        n_blastocysts += 1
        img = str(ws.get((r, 2), ""))
        d_key = next(d for d in date_order if d in img)
        period = batch_stats[d_key]["period"]
        tr = ws.get((r, 4))  # '-', 0, or 1

        s_m1 = max(int(ws[(r, 5)]), int(ws[(r, 7)]))
        s_m2 = max(int(ws[(r, 9)]), int(ws[(r, 11)]))
        s_m3 = max(int(ws[(r, 13)]), int(ws[(r, 15)]))

        if s_m1 == 4 or s_m2 == 4:
            fg = "M1_2"
        elif s_m3 == 4:
            fg = "M3"
        else:
            fg = "Other"

        mg = max(s_m1, s_m2, s_m3)

        if tr == "-":
            g4_groups[fg]["c"] += 1
            batch_stats[d_key]["c"] += 1
            period_grade[(period, mg)]["c"] += 1
        elif tr in (0, 1):
            g4_groups[fg]["l"] += 1
            batch_stats[d_key]["l"] += 1
            period_grade[(period, mg)]["l"] += 1
            max_grade_linked[mg]["l"] += 1
            m2_grade_linked[s_m2]["l"] += 1
            if tr == 1:
                g4_groups[fg]["y"] += 1
                batch_stats[d_key]["y"] += 1
                period_grade[(period, mg)]["y"] += 1
                max_grade_linked[mg]["y"] += 1
                m2_grade_linked[s_m2]["y"] += 1

    # Principal transfer total retained from the signed historical transcription.
    # The optional XML token check below is not a count-extraction verification.
    total_transfers = 75
    if xml_path is not None:
        xml_txt = Path(xml_path).read_text(encoding="utf-8", errors="ignore")
        if "38" not in xml_txt:
            raise AssertionError("Mashiko XML missing expected focal recovery anchor 38")
    linked_total = sum(v["l"] for v in g4_groups.values())
    H_failures = total_transfers - linked_total  # 75 - 65 = 10

    # Operator B: M1_2 ("1") vs M3 ("0") with Other ("other")
    groups_b = [
        GroupB("1", g4_groups["M1_2"]["l"], g4_groups["M1_2"]["y"], g4_groups["M1_2"]["c"]),
        GroupB("0", g4_groups["M3"]["l"], g4_groups["M3"]["y"], g4_groups["M3"]["c"]),
        GroupB("other", g4_groups["Other"]["l"], g4_groups["Other"]["y"], g4_groups["Other"]["c"]),
    ]
    op_b_res = solve_operator_b(groups_b, H_failures, focal_group_1="1", focal_group_0="0")
    op_b_profile = compute_subtotal_recovery_profile(
        groups_b, H_failures, recover_group_id="1", focal_group_1="1", focal_group_0="0"
    )

    # Operator C1: Date-omission analysis
    batches_c = [
        BatchRecordC(
            batch_id=d,
            period=batch_stats[d]["period"],
            l_linked=batch_stats[d]["l"],
            y_success=batch_stats[d]["y"],
            d_capacity=batch_stats[d]["c"],
        )
        for d in date_order
    ]
    omission_res = solve_batch_omission(batches_c, H_failures)

    # Operator C2: Symmetric Kitagawa under S1 and union of S1 + 2 single-recovery regradings
    def make_strata(move_period: int | None) -> tuple[StratumC, ...]:
        out = []
        for k in (1, 2, 3, 4):
            l0, y0, c0 = period_grade[(0, k)]["l"], period_grade[(0, k)]["y"], period_grade[(0, k)]["c"]
            l1, y1, c1 = period_grade[(1, k)]["l"], period_grade[(1, k)]["y"], period_grade[(1, k)]["c"]
            if move_period == 0:
                if k == 1:
                    l0 += 1
                    y0 += 1
                elif k == 2:
                    l0 -= 1
                    y0 -= 1
            elif move_period == 1:
                if k == 1:
                    l1 += 1
                    y1 += 1
                elif k == 2:
                    l1 -= 1
                    y1 -= 1
            out.append(StratumC(f"grade_{k}", l0=l0, y0=y0, c0=c0, l1=l1, y1=y1, c1=c1))
        return tuple(out)

    scen_s1 = KitagawaScenario("S1", make_strata(None))
    scen_alt0 = KitagawaScenario("Alt_move_period0_G2_to_G1", make_strata(0))
    scen_alt1 = KitagawaScenario("Alt_move_period1_G2_to_G1", make_strata(1))

    kit_s1 = solve_kitagawa_decomposition([scen_s1], H_failures, method="dp")
    kit_union = solve_kitagawa_decomposition(
        [scen_s1, scen_alt0, scen_alt1], H_failures, method="dp"
    )

    # Operator C3: Source reconciliation against published figure panel counts
    reconcil = reconcile_count_pairs(
        [
            {
                "label": "Maximum grade 1",
                "y_a": 13,
                "n_a": 19,
                "y_b": max_grade_linked[1]["y"],
                "n_b": max_grade_linked[1]["l"],
            },
            {
                "label": "Maximum grade 2",
                "y_a": 8,
                "n_a": 15,
                "y_b": max_grade_linked[2]["y"],
                "n_b": max_grade_linked[2]["l"],
            },
            {
                "label": "Second-mitosis grade 2",
                "y_a": 6,
                "n_a": 10,
                "y_b": m2_grade_linked[2]["y"],
                "n_b": m2_grade_linked[2]["l"],
            },
            {
                "label": "Second-mitosis grade 4",
                "y_a": 2,
                "n_a": 4,
                "y_b": m2_grade_linked[4]["y"],
                "n_b": m2_grade_linked[4]["l"],
            },
        ]
    )

    return {
        "source_provenance": {
            "study": "Mashiko et al. 2020 (PMC6972754)",
            "ingestion_mode": "direct_xlsx_parsing_with_external_text_and_figure_inputs",
            "source_file_read_this_run": True,
            "worksheet": "Sheet1",
            "sha256": sha,
            "external_input_note": (
                "The workbook is parsed directly, but total_transfers=75 and the "
                "published figure comparators are literal inputs retained from the "
                "historical transcription. The optional XML check is only a presence "
                "check and does not establish the provenance of those inputs."
            ),
            "external_inputs": {
                "total_transfers": total_transfers,
                "published_figure_y_n": {
                    "maximum_grade_1": [13, 19],
                    "maximum_grade_2": [8, 15],
                    "second_mitosis_grade_2": [6, 10],
                    "second_mitosis_grade_4": [2, 4],
                },
                "source_verification_in_this_function": "not_performed",
            },
            "recorded_blastocysts": n_blastocysts,
            "linked_transfers": linked_total,
            "unlinked_known_failures_H": H_failures,
        },
        "operator_B": op_b_res.to_dict(digits=2),
        "operator_B_subtotal_recovery": op_b_profile,
        "operator_C_batch_omission": omission_res.to_dict(digits=2),
        "operator_C_kitagawa_S1": kit_s1.to_dict(digits=2),
        "operator_C_kitagawa_union_3_scenarios": kit_union.to_dict(digits=2),
        "operator_C_source_reconciliation": reconcil,
    }


# Literal PDF row transcription, not PDF parser output: Ajduk 2011,
# Supplementary Table S3 (19.5 dpc rows 3..10; rows 1..2 are 6.5 dpc).
AJDUK_TABLE_S3_ROWS = (
    {"row": 1, "group": "high", "dpc": "6.5", "transferred": 6, "pups_or_embryos": 5},
    {"row": 2, "group": "low", "dpc": "6.5", "transferred": 6, "pups_or_embryos": 1},
    {"row": 3, "group": "high", "dpc": "19.5", "transferred": 5, "pups_or_embryos": 4},
    {"row": 4, "group": "high", "dpc": "19.5", "transferred": 9, "pups_or_embryos": 7},
    {"row": 5, "group": "high", "dpc": "19.5", "transferred": 5, "pups_or_embryos": 5},
    {"row": 6, "group": "high", "dpc": "19.5", "transferred": 5, "pups_or_embryos": 5},
    {"row": 7, "group": "low", "dpc": "19.5", "transferred": 5, "pups_or_embryos": 3},
    {"row": 8, "group": "low", "dpc": "19.5", "transferred": 6, "pups_or_embryos": 1},
    {"row": 9, "group": "low", "dpc": "19.5", "transferred": 4, "pups_or_embryos": 1},
    {"row": 10, "group": "low", "dpc": "19.5", "transferred": 4, "pups_or_embryos": 1},
)

# Literal PDF row transcription, not PDF parser output: Yanez 2016,
# Supplementary Table 1 (Mouse live birth experiments, p. 8).
YANEZ_SUPP_TABLE_1_TRIALS = (
    {"trial": 1, "n_per_arm": 14, "viable_live_births": 9, "nonviable_live_births": 3, "control_live_births": 6},
    {"trial": 2, "n_per_arm": 12, "viable_live_births": 8, "nonviable_live_births": 2, "control_live_births": 6},
    {"trial": 3, "n_per_arm": 14, "viable_live_births": 10, "nonviable_live_births": 2, "control_live_births": 7},
    {"trial": 4, "n_per_arm": 15, "viable_live_births": 12, "nonviable_live_births": 6, "control_live_births": 8},
)


def recalculate_ajduk_and_yanez_d1() -> dict[str, Any]:
    """Verify D1 arithmetic from the retained Ajduk and Yanez PDF row transcriptions.

    No PDF file is opened or parsed by this function.  Source rows, selected
    endpoint and ingestion mode are retained in each result so an independent
    reviewer can distinguish row-transcription verification from source parsing.
    The original PDF still requires separate visual/textual source verification.
    """
    ajduk_high = [r for r in AJDUK_TABLE_S3_ROWS if r["dpc"] == "19.5" and r["group"] == "high"]
    ajduk_low = [r for r in AJDUK_TABLE_S3_ROWS if r["dpc"] == "19.5" and r["group"] == "low"]
    a_n1 = sum(r["transferred"] for r in ajduk_high)
    a_y1 = sum(r["pups_or_embryos"] for r in ajduk_high)
    a_n0 = sum(r["transferred"] for r in ajduk_low)
    a_y0 = sum(r["pups_or_embryos"] for r in ajduk_low)
    res_ajduk = solve_operator_d1(n1=a_n1, y1=a_y1, n0=a_n0, y0=a_y0, digits=2)

    y_n1 = sum(t["n_per_arm"] for t in YANEZ_SUPP_TABLE_1_TRIALS)
    y_y1 = sum(t["viable_live_births"] for t in YANEZ_SUPP_TABLE_1_TRIALS)
    y_n0 = sum(t["n_per_arm"] for t in YANEZ_SUPP_TABLE_1_TRIALS)
    y_y0 = sum(t["nonviable_live_births"] for t in YANEZ_SUPP_TABLE_1_TRIALS)
    res_yanez = solve_operator_d1(n1=y_n1, y1=y_y1, n0=y_n0, y0=y_y0, digits=2)

    ajduk_result = res_ajduk.to_dict(digits=2)
    ajduk_result["source_provenance"] = {
        "study": "Ajduk et al. 2011",
        "ingestion_mode": "pdf_row_level_transcription_verification",
        "original_filename": "ncomms1424-s1.pdf",
        "source_location": "Supplementary Table S3, trial rows 1-10; endpoint selection: 19.5 dpc, rows 3-10",
        "pdf_parsed_by_this_function": False,
        "source_file_read_this_run": False,
        "row_transcription_verified_against_pdf_in_this_function": False,
        "verification_scope": "Integer aggregation and exact solver arithmetic from the stored transcription only",
        "transcribed_rows": [dict(row) for row in AJDUK_TABLE_S3_ROWS],
        "selected_rows": [row["row"] for row in AJDUK_TABLE_S3_ROWS if row["dpc"] == "19.5"],
        "excluded_rows_note": "Rows 1-2 report the distinct 6.5 dpc endpoint and are excluded.",
    }
    yanez_result = res_yanez.to_dict(digits=2)
    yanez_result["source_provenance"] = {
        "study": "Yanez et al. 2016",
        "ingestion_mode": "pdf_row_level_transcription_verification",
        "original_filename": "41467_2016_BFncomms10809_MOESM1344_ESM.pdf",
        "source_location": "Supplementary Table 1, page 8, Mouse live birth experiments, trials 1-4",
        "pdf_parsed_by_this_function": False,
        "source_file_read_this_run": False,
        "row_transcription_verified_against_pdf_in_this_function": False,
        "verification_scope": "Integer aggregation and exact solver arithmetic from the stored transcription only",
        "transcribed_rows": [dict(row) for row in YANEZ_SUPP_TABLE_1_TRIALS],
        "selected_arms": ["viable", "nonviable"],
        "excluded_arm_note": "The transcribed control arm is retained for traceability but is not part of this two-arm D1 contrast.",
    }
    return {"ajduk_2011": ajduk_result, "yanez_2016": yanez_result}


def recalculate_currie_from_xlsx(xlsx_path: str | Path) -> dict[str, Any]:
    """Recalculate Historical Case 5 (Currie 2022, Operator D2, 3 rules) from MOESM17 XLSX."""
    p = Path(xlsx_path)
    sha = hashlib.sha256(p.read_bytes()).hexdigest()
    sheets = read_xlsx_sheets_stdlib(p)

    ws4b = sheets["Figure 4B"]
    max_r4b = max(r for (r, _) in ws4b.keys())
    S_pos = sum(1 for r in range(3, max_r4b + 1) if ws4b.get((r, 3)) is not None)
    F_neg = sum(1 for r in range(3, max_r4b + 1) if ws4b.get((r, 4)) is not None)

    ws6e = sheets["Figure 6E"]
    max_r6e = max(r for (r, _) in ws6e.keys())
    e6_labels: dict[int, str] = {}
    for r in range(4, max_r6e + 1):
        eno = ws6e.get((r, 2))
        if isinstance(eno, int):
            e6_labels[eno] = str(ws6e.get((r, 4), "")).strip().lower()

    ws6b = sheets["Figure 6B"]
    embs_6b: dict[int, dict[str, list[float]]] = {}
    cur_e: int | None = None
    # Embryo rows in Figure 6B occupy rows 4..163 (before secondary summary block)
    for r in range(4, 165):
        eno = ws6b.get((r, 2))
        if isinstance(eno, int) and 1 <= eno <= 80:
            cur_e = eno
        raw_cell = str(ws6b.get((r, 3), "") or "").strip().lower().replace(" ", "")
        if cur_e is not None and raw_cell in ("cell1", "cell2"):
            nucs = [
                float(ws6b[(r, c)])
                for c in (4, 5, 6, 7, 8)
                if isinstance(ws6b.get((r, c)), (int, float))
            ]
            embs_6b.setdefault(cur_e, {})[raw_cell] = nucs

    # Rule 1: Published broad variant (Figure 6E)
    a1 = sum(1 for e in range(1, S_pos + 1) if e6_labels[e] == "yes")
    u1 = sum(1 for e in range(1, S_pos + 1) if e6_labels[e] == "n/a")

    # Rule 2: Measurements required in both cells (Figure 6B)
    a2 = 0
    neg2 = 0
    for e in range(1, S_pos + 1):
        c1 = embs_6b[e].get("cell1", [])
        c2 = embs_6b[e].get("cell2", [])
        if len(c1) > 1 or len(c2) > 1 or any(x < 10.0 for x in c1 + c2):
            a2 += 1
        elif len(c1) == 1 and len(c2) == 1:
            neg2 += 1
    u2 = S_pos - a2 - neg2

    # Rule 3: Any measured nucleus < 10 um (Figure 6B)
    a3 = 0
    neg3 = 0
    for e in range(1, S_pos + 1):
        c1 = embs_6b[e].get("cell1", [])
        c2 = embs_6b[e].get("cell2", [])
        if any(x < 10.0 for x in c1 + c2):
            a3 += 1
        elif len(c1) >= 1 and len(c2) >= 1:
            neg3 += 1
    u3 = S_pos - a3 - neg3

    res_r1 = solve_operator_d2(
        S_pos=S_pos, F_neg=F_neg, a_known_pheno_pos_in_S=a1, u_unknown_in_S=u1
    )
    res_r2 = solve_operator_d2(
        S_pos=S_pos, F_neg=F_neg, a_known_pheno_pos_in_S=a2, u_unknown_in_S=u2
    )
    res_r3 = solve_operator_d2(
        S_pos=S_pos, F_neg=F_neg, a_known_pheno_pos_in_S=a3, u_unknown_in_S=u3
    )

    return {
        "source_provenance": {
            "study": "Currie et al. 2022 (PMC9643329)",
            "ingestion_mode": "direct_xlsx_parsing_and_row_tally",
            "source_file_read_this_run": True,
            "worksheets": ["Figure 4B", "Figure 6B", "Figure 6E"],
            "sha256": sha,
            "S_pos": S_pos,
            "F_neg": F_neg,
        },
        "published_broad_variant": res_r1.to_dict(digits=2),
        "measurements_required_in_both_cells": res_r2.to_dict(digits=2),
        "any_measured_nucleus_lt_10um": res_r3.to_dict(digits=2),
    }
