"""Deterministic offline source excerpt and integer count replay for GENESIS audits."""

from __future__ import annotations

import csv
import re
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path
from typing import Any

_NS_MAIN = "http://schemas.openxmlformats.org/spreadsheetml/2006/main"
_NS_REL = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
_NS_PKG_REL = "http://schemas.openxmlformats.org/package/2006/relationships"
_ENGLISH_CARDINALS = dict(zip(
    "zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen twenty".split(),
    range(21),
))


def norm(text: str) -> str:
    """Normalize all Unicode whitespace runs into single ASCII spaces."""
    return " ".join(str(text).split())


def pointer(document: Any, json_pointer: str) -> Any:
    """Resolve an RFC 6901 JSON Pointer (e.g. '/operator_inputs/.../0/n_total')."""
    if json_pointer == "":
        return document
    if not json_pointer.startswith("/"):
        raise ValueError(f"JSON pointer must start with '/': {json_pointer!r}")
    cur = document
    for raw_token in json_pointer[1:].split("/"):
        token = raw_token.replace("~1", "/").replace("~0", "~")
        if isinstance(cur, list):
            cur = cur[int(token)]
        elif isinstance(cur, dict):
            cur = cur[token]
        else:
            raise KeyError(f"Cannot traverse {token!r} on {type(cur).__name__}")
    return cur


def _local_tag(tag: str) -> str:
    return tag.split("}", 1)[1] if "}" in tag else tag


def read_xml(path: str | Path) -> ET.Element:
    """Parse a JATS XML file and return its root <article> Element."""
    return ET.parse(Path(path)).getroot()


def node_text(node: ET.Element) -> str:
    """Concatenate all descendant text fragments of an XML element."""
    return "".join(node.itertext())


def resolve_xpath_1based(root: ET.Element, xpath: str) -> ET.Element:
    """Resolve a positional path or the frozen v2 unique ElementTree selector."""
    if not xpath.startswith("/"):
        if not xpath.startswith('./'):
            raise ValueError(f"Unsupported XPath: {xpath!r}")
        matches = root.findall(xpath)
        if len(matches) != 1:
            raise ValueError(f"Relative XPath must identify exactly one element, found {len(matches)}: {xpath!r}")
        return matches[0]
    steps = [s for s in xpath.split("/") if s]
    if not steps:
        raise ValueError(f"Empty XPath: {xpath!r}")

    def parse_step(step: str) -> tuple[str, int]:
        m = re.match(r"^([A-Za-z0-9_.:-]+)(?:\[(\d+)\])?$", step)
        if not m:
            raise ValueError(f"Unsupported XPath step syntax: {step!r} in {xpath!r}")
        tag = m.group(1)
        idx = int(m.group(2)) if m.group(2) else 1
        return tag, idx

    root_tag, root_idx = parse_step(steps[0])
    if _local_tag(root.tag) != root_tag or root_idx != 1:
        raise KeyError(f"Root mismatch for {xpath!r}: actual root is <{_local_tag(root.tag)}>")

    cur = root
    for step in steps[1:]:
        tag, idx = parse_step(step)
        matches = [ch for ch in list(cur) if isinstance(ch.tag, str) and _local_tag(ch.tag) == tag]
        if idx < 1 or idx > len(matches):
            raise KeyError(
                f"XPath step {step!r} out of range (found {len(matches)} <{tag}> children) in {xpath!r}"
            )
        cur = matches[idx - 1]
    return cur


def _col_to_idx(col_str: str) -> int:
    idx = 0
    for ch in col_str:
        idx = idx * 26 + (ord(ch) - ord("A") + 1)
    return idx


def _parse_cell_ref(cell_ref: str) -> tuple[int, int]:
    m = re.match(r"^([A-Z]+)([1-9][0-9]*)$", cell_ref.strip())
    if not m:
        raise ValueError(f"Invalid Excel cell reference: {cell_ref!r}")
    return int(m.group(2)), _col_to_idx(m.group(1))


def _parse_cell_range(cell_range: str) -> tuple[int, int, int, int]:
    parts = cell_range.split(":")
    if len(parts) == 1:
        r1, c1 = _parse_cell_ref(parts[0])
        return r1, c1, r1, c1
    if len(parts) == 2:
        r1, c1 = _parse_cell_ref(parts[0])
        r2, c2 = _parse_cell_ref(parts[1])
        if r1 > r2 or c1 > c2:
            raise ValueError(f"Inverted Excel cell_range: {cell_range!r}")
        return r1, c1, r2, c2
    raise ValueError(f"Invalid Excel cell_range: {cell_range!r}")


_XLSX_CACHE: dict[Path, dict[str, dict[tuple[int, int], tuple[Any, bool]]]] = {}
_XLSX_FORMULAS: dict[Path, dict[str, dict[tuple[int, int], str]]] = {}


def _load_xlsx_cached(path: Path) -> dict[str, dict[tuple[int, int], tuple[Any, bool]]]:
    """Load XLSX sheets -> {(row, col): (value, is_pct_format)} with percentage-style detection."""
    resolved = path.resolve()
    if resolved in _XLSX_CACHE:
        return _XLSX_CACHE[resolved]

    with zipfile.ZipFile(resolved, "r") as zf:
        shared_strings: list[str] = []
        if "xl/sharedStrings.xml" in zf.namelist():
            ss_root = ET.fromstring(zf.read("xl/sharedStrings.xml"))
            for si in ss_root.findall(f"{{{_NS_MAIN}}}si"):
                shared_strings.append("".join(t.text or "" for t in si.iter(f"{{{_NS_MAIN}}}t")))

        # Detect percentage number formats in xl/styles.xml
        pct_xf_indices: set[int] = set()
        if "xl/styles.xml" in zf.namelist():
            st_root = ET.fromstring(zf.read("xl/styles.xml"))
            custom_fmt: dict[int, str] = {}
            for nf in st_root.findall(f".//{{{_NS_MAIN}}}numFmt"):
                custom_fmt[int(nf.attrib["numFmtId"])] = nf.attrib.get("formatCode", "")
            cell_xfs = st_root.find(f"{{{_NS_MAIN}}}cellXfs")
            if cell_xfs is not None:
                for idx, xf in enumerate(cell_xfs.findall(f"{{{_NS_MAIN}}}xf")):
                    nf_id = int(xf.attrib.get("numFmtId", "0"))
                    # Built-in Excel percentage numFmtIds are 9 ("0%") and 10 ("0.00%")
                    if nf_id in (9, 10) or "%" in custom_fmt.get(nf_id, ""):
                        pct_xf_indices.add(idx)

        wb_root = ET.fromstring(zf.read("xl/workbook.xml"))
        rels_root = ET.fromstring(zf.read("xl/_rels/workbook.xml.rels"))
        rel_map: dict[str, str] = {}
        for rel in rels_root.findall(f"{{{_NS_PKG_REL}}}Relationship"):
            target = rel.attrib["Target"].lstrip("/")
            if not target.startswith("xl/"):
                target = f"xl/{target}"
            rel_map[rel.attrib["Id"]] = target

        sheets: dict[str, dict[tuple[int, int], tuple[Any, bool]]] = {}
        formula_sheets: dict[str, dict[tuple[int, int], str]] = {}
        for sh in wb_root.findall(f".//{{{_NS_MAIN}}}sheet"):
            sname = sh.attrib["name"]
            rid = sh.attrib[f"{{{_NS_REL}}}id"]
            ws_root = ET.fromstring(zf.read(rel_map[rid]))
            cells: dict[tuple[int, int], tuple[Any, bool]] = {}
            formula_cells: dict[tuple[int, int], str] = {}
            shared_formulas: dict[str, tuple[str, str]] = {}
            pending_shared: list[tuple[int, int, str, str]] = []
            for c_el in ws_root.findall(f".//{{{_NS_MAIN}}}c"):
                ref = c_el.attrib.get("r", "")
                m = re.match(r"^([A-Z]+)([1-9][0-9]*)$", ref)
                if not m:
                    continue
                col_i = _col_to_idx(m.group(1))
                row_i = int(m.group(2))
                f_el = c_el.find(f"{{{_NS_MAIN}}}f")
                if f_el is not None:
                    if f_el.text:
                        formula_cells[(row_i, col_i)] = '=' + f_el.text
                        if f_el.get('t') == 'shared':
                            shared_formulas[f_el.attrib['si']] = ('=' + f_el.text, ref)
                    elif f_el.get('t') == 'shared':
                        pending_shared.append((row_i, col_i, ref, f_el.attrib['si']))
                    else:
                        formula_cells[(row_i, col_i)] = '='
                s_idx = int(c_el.attrib.get("s", "-1"))
                is_pct = s_idx in pct_xf_indices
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
                elif c_type == "b":
                    val = bool(int(v_el.text))
                elif c_type == "e":
                    val = v_el.text
                else:
                    raw = v_el.text.strip()
                    try:
                        f_val = float(raw)
                        i_val = int(round(f_val))
                        if abs(f_val - i_val) == 0.0 and ("e" not in raw.lower()):
                            val = i_val
                        else:
                            val = f_val
                    except ValueError:
                        val = raw
                cells[(row_i, col_i)] = (val, is_pct)
            if pending_shared:
                from openpyxl.formula.translate import Translator
                for row_i, col_i, ref, si in pending_shared:
                    base_formula, origin = shared_formulas[si]
                    formula_cells[(row_i, col_i)] = Translator(base_formula, origin=origin).translate_formula(ref)
            sheets[sname] = cells
            formula_sheets[sname] = formula_cells

    _XLSX_CACHE[resolved] = sheets
    _XLSX_FORMULAS[resolved] = formula_sheets
    return sheets


def source_excerpt(evidence: dict[str, Any], root: str | Path, *, formula_view: bool = False) -> str:
    """Extract literal text excerpt from a source_evidence or count_evidence locator."""
    base = Path(root)
    src_path = base / evidence["source_path"]
    if not src_path.is_file():
        raise FileNotFoundError(f"Missing source file: {src_path}")

    fmt = evidence["format"]
    if fmt == "jats_xml":
        xml_root = read_xml(src_path)
        node = resolve_xpath_1based(xml_root, evidence["xpath"])
        # The frozen v2 reader normalized Unicode spaces before regex matching.
        # Preserve that contract without editing any source bytes or audit keys.
        return norm(node_text(node))

    if fmt == "xlsx":
        sheets = _load_xlsx_cached(src_path)
        sname = evidence["sheet"]
        if sname not in sheets:
            raise KeyError(f"Worksheet {sname!r} not found in {evidence['source_path']}")
        ws = sheets[sname]
        cr = evidence.get("cell_range") or evidence.get("cell")
        if not cr:
            raise ValueError("xlsx evidence requires 'cell_range' or 'cell'")
        r1, c1, r2, c2 = _parse_cell_range(cr)
        rows_txt: list[str] = []
        for r in range(r1, r2 + 1):
            row_vals: list[str] = []
            for c in range(c1, c2 + 1):
                val, _ = ws.get((r, c), (None, False))
                # Frozen anchors quote the formula token, not its cached result.
                if formula_view:
                    val = _XLSX_FORMULAS[src_path.resolve()][sname].get((r, c), val)
                if val is not None and str(val) != "":
                    row_vals.append(str(val))
            if row_vals:
                rows_txt.append("\t".join(row_vals))
        return "\n".join(rows_txt)

    if fmt == "csv":
        r_start = int(evidence["row_start"])
        r_end = int(evidence["row_end"])
        lines = src_path.read_text(encoding="utf-8", errors="replace").splitlines()
        if r_start < 1 or r_end > len(lines) or r_start > r_end:
            raise IndexError(f"CSV row range {r_start}..{r_end} out of bounds (1..{len(lines)})")
        out_rows: list[str] = []
        for row in csv.reader(lines[r_start - 1 : r_end]):
            out_rows.append("\t".join(cell for cell in row if cell != ""))
        return "\n".join(out_rows)

    if fmt == "pdf":
        # Textual PDF evidence only. Image tables are not OCR'ed or inferred.
        from pypdf import PdfReader
        page = evidence.get("page")
        reader = PdfReader(src_path)
        if isinstance(page, bool) or not isinstance(page, int) or not 1 <= page <= len(reader.pages):
            raise ValueError("PDF page must be a valid one-based integer")
        return reader.pages[page - 1].extract_text() or ""

    raise ValueError(f"Unsupported format in offline replay: {fmt!r}")


def published_sum_provenance(mapping: dict[str, Any], root: str | Path) -> dict[str, Any] | None:
    """Verify a published cached SUM against its literal integer source cells.

    This is a source-reported aggregate, not a new direct observation. Arbitrary
    formulas, percentages, nested formulas and reconstructed rates are rejected.
    """
    path = (Path(root) / mapping['source_path']).resolve()
    sheets = _load_xlsx_cached(path)
    sheet = mapping['sheet']
    row, col = _parse_cell_ref(mapping['cell'])
    formula = _XLSX_FORMULAS[path][sheet].get((row, col))
    if formula is None:
        return None
    match = re.fullmatch(r'=SUM\(([A-Z]+[1-9]\d*:[A-Z]+[1-9]\d*)\)', formula, re.I)
    if not match:
        raise ValueError('Only a source-published SUM over direct integer cells is replayable as an aggregate')
    r1,c1,r2,c2 = _parse_cell_range(match.group(1).upper())
    terms, blank_cells = [], []
    total = 0
    from openpyxl.utils.cell import get_column_letter
    for r in range(r1,r2+1):
        for c in range(c1,c2+1):
            coord = f'{get_column_letter(c)}{r}'
            value, pct = sheets[sheet].get((r,c), (None,False))
            if (r,c) in _XLSX_FORMULAS[path][sheet]:
                raise ValueError('A published count SUM must not depend on another formula')
            if value is None:
                blank_cells.append(coord)
                continue  # Excel SUM ignores blank cells; no observed zero is imputed.
            if pct or isinstance(value,bool) or not isinstance(value,int) or value < 0:
                raise ValueError(f'Non-count term in published integer SUM: {sheet}!{coord}')
            terms.append({'cell':coord,'literal_integer':value})
            total += value
    cached, pct = sheets[sheet][(row,col)]
    if pct or isinstance(cached,bool) or not isinstance(cached,int) or cached != total:
        raise ValueError('Published cached SUM is absent, noninteger or disagrees with its direct source terms')
    return {'value_origin':'source_published_cached_integer_sum', 'source_path':mapping['source_path'],
            'sheet':sheet,'cell':mapping['cell'],'formula':formula,'cached_integer':cached,
            'exact_sum_of_literal_integers':total,'source_terms':terms,'blank_cells_ignored_by_sum':blank_cells,
            'not_an_independent_biological_observation':True,'derived_from_percentage':False}


def replay_count(mapping: dict[str, Any], root: str | Path) -> int:
    """Replay an integer count from a count_evidence entry (`cell_integer` or `literal_regex`)."""
    base = Path(root)
    src_path = base / mapping["source_path"]
    mode = mapping["mode"]

    if mode == "cell_integer":
        if mapping.get("format") != "xlsx":
            raise ValueError("cell_integer mode requires format == 'xlsx'")
        if mapping.get("group") is not None:
            raise ValueError("cell_integer mode requires group == null")
        sheets = _load_xlsx_cached(src_path)
        sname = mapping["sheet"]
        ws = sheets[sname]
        r, c = _parse_cell_ref(mapping["cell"])
        val, is_pct = ws.get((r, c), (None, False))
        if (r, c) in _XLSX_FORMULAS[src_path.resolve()][sname]:
            return published_sum_provenance(mapping, root)['cached_integer']
        if is_pct:
            raise ValueError(
                f"Cell {sname}!{mapping['cell']} uses Excel percentage formatting; integer required"
            )
        if isinstance(val, bool) or not isinstance(val, int):
            raise ValueError(
                f"Cell {sname}!{mapping['cell']} does not hold a direct integer: {val!r}"
            )
        return val

    if mode == "literal_regex":
        excerpt = source_excerpt(mapping, base)
        matches = list(re.finditer(mapping["pattern"], excerpt, flags=re.MULTILINE))
        if len(matches) != 1:
            raise ValueError(
                f"Pattern {mapping['pattern']!r} must match exactly once, found {len(matches)} in excerpt {excerpt[:120]!r}"
            )
        m0 = matches[0]
        grp_idx = int(mapping["group"])
        start, end = m0.span(grp_idx)
        before, after = excerpt[:start], excerpt[end:]
        percentage_token = bool(re.match(r"(?:\.0+)?\s*(?:%|percent\b|per\s+cent\b)", after, re.I))
        decimal_truncation = bool(re.match(r"\.\d", after)) and not bool(
            re.match(r"\.0+(?:\D|$)", after)
        )
        interior_digit = bool(re.search(r"(?:[\d.]|\d,)$", before)) or bool(
            re.match(r"(?:\d|,\d)", after)
        )
        if percentage_token or decimal_truncation or interior_digit:
            raise ValueError(
                f"Regex capture in {mapping['field']} hits percentage/decimal/interior digit: {excerpt[max(0, start-5):end+8]!r}"
            )
        raw_tok = m0.group(grp_idx)
        if raw_tok.lower() in _ENGLISH_CARDINALS:
            if re.search(r"[A-Za-z]$", before) or re.match(r"[A-Za-z]", after):
                raise ValueError("Cardinal capture is a partial word")
            return _ENGLISH_CARDINALS[raw_tok.lower()]
        if not re.fullmatch(r"(?:0|[1-9]\d*|[1-9]\d{0,2}(?:,\d{3})+)", raw_tok):
            raise ValueError(f"Captured token is not a complete unsigned integer: {raw_tok!r}")
        return int(raw_tok.replace(",", ""))

    raise ValueError(f"Unsupported count_evidence mode: {mode!r}")
