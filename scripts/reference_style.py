"""Deterministic Nature-style rendering of already verified bibliographic fields.

This module never queries or invents bibliographic metadata. Raw metadata files
are preserved. Up to five authors are listed; longer lists use the first author
followed by ``et al.``. Journal names are retained in their verified full form,
rather than guessing abbreviations. Supplemental numbers have a separate scope.
"""
from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path
import xml.etree.ElementTree as ET


def normalized_name_case(value: str) -> str:
    value = " ".join(str(value).split())
    return value.title() if value.isupper() else value


def initials(given: str, *, compact_initials: bool = False) -> str:
    """Preserve initial order and hyphenated initials without expanding names."""
    given = " ".join(str(given).split())
    if compact_initials:
        letters = [c for c in given if c.isalpha()]
        return " ".join(c.upper() + "." for c in letters)
    parts = []
    for token in given.split():
        subparts = re.findall(r"[^\W\d_]+", token, flags=re.UNICODE)
        if not subparts:
            continue
        if "-" in token:
            parts.append("-".join(x[0].upper() + "." for x in subparts))
        elif len(subparts) > 1:
            parts.extend(x[0].upper() + "." for x in subparts)
        elif len(token.rstrip(".")) <= 3 and token.rstrip(".").isupper() and "." not in token:
            parts.extend(c + "." for c in token)
        else:
            parts.append(subparts[0][0].upper() + ".")
    return " ".join(parts)


def format_author(author: dict | str) -> str:
    if isinstance(author, dict):
        if author.get("family"):
            family = normalized_name_case(author["family"])
            given = initials(author.get("given", ""))
            return f"{family}, {given}" if given else family
        if author.get("name"):
            return normalized_name_case(author["name"])
        raise ValueError("Author metadata has neither family nor collective name")
    # Archived empirical records use PubMed-style surname plus compact initials.
    author = " ".join(str(author).split())
    match = re.fullmatch(r"(.+) ([A-Z]{1,8})", author)
    if not match:
        raise ValueError(f"Unrecognized author format; structured metadata required: {author!r}")
    return f"{normalized_name_case(match.group(1))}, {initials(match.group(2), compact_initials=True)}"


def format_authors(authors: list) -> str:
    if not authors:
        return ""
    rendered = [format_author(a) for a in authors[:5]]
    if len(authors) > 5:
        return rendered[0] + " et al."
    if len(rendered) == 1:
        return rendered[0]
    return ", ".join(rendered[:-1]) + " & " + rendered[-1]


def normalize_doi(doi: str) -> str:
    value = str(doi).strip()
    value = re.sub(r"^(?:https?://(?:dx\.)?doi\.org/|doi:\s*)", "", value, flags=re.I)
    if not re.fullmatch(r"10\.\d{4,9}/\S+", value):
        raise ValueError(f"Missing or malformed verified DOI: {doi!r}")
    return "https://doi.org/" + value


def _text(element: ET.Element | None) -> str:
    return " ".join("".join(element.itertext()).split()) if element is not None else ""


def source_fields(record: dict, root: Path) -> dict:
    """Read volume/pages/structured names from the record's hashed source only."""
    path = record.get("source_path") or record.get("source_response_path")
    if not path:
        return {}
    source = root / path
    if not source.is_file():
        raise FileNotFoundError(f"Verified bibliography source missing: {path}")
    expected = record.get("source_sha256")
    if expected and hashlib.sha256(source.read_bytes()).hexdigest() != expected:
        raise ValueError(f"Verified bibliography source hash mismatch: {path}")
    if source.suffix == ".xml":
        tree = ET.parse(source)
        meta = tree.find("./front/article-meta")
        if meta is None:
            raise ValueError(f"JATS article-meta absent: {path}")
        authors = []
        for contrib in meta.findall("./contrib-group/contrib"):
            if contrib.get("contrib-type") not in (None, "author"):
                continue
            name = contrib.find("name")
            if name is not None:
                authors.append({"family": _text(name.find("surname")), "given": _text(name.find("given-names"))})
            elif contrib.find("collab") is not None:
                authors.append({"name": _text(contrib.find("collab"))})
        start, end = _text(meta.find("fpage")), _text(meta.find("lpage"))
        return {
            "authors": authors,
            "volume": _text(meta.find("volume")),
            "pages": start + ("–" + end if end and end != start else ""),
            "article_number": _text(meta.find("elocation-id")),
        }
    if source.suffix == ".json":
        raw = json.loads(source.read_text(encoding="utf-8"))
        message = raw.get("message", raw)
        return {"authors": message.get("author", []), "volume": message.get("volume", ""),
                "pages": message.get("page", ""), "article_number": message.get("article-number", "")}
    return {}


def markdown_literal(value: str) -> str:
    """Escape metadata punctuation without changing the archived metadata."""
    return re.sub(r"([\\`*_\[\]])", lambda m: "\\" + m.group(1), value)


def display_corrections(record: dict, root: Path | None, policy_path: Path | None = None) -> dict:
    """Apply declared display edits and independently sourced missing fields.

    Original verified records are never modified. Additional bibliography fields
    must resolve to the exact DOI and value in an archived, hash-bound source.
    """
    if root is None:
        return {}
    policy_path = policy_path or (root / 'References/display_corrections.json')
    if not policy_path.is_file():
        return {}
    policy = json.loads(policy_path.read_text(encoding='utf-8'))
    doi = str(record['doi']).lower()
    result = {}
    journal = str(record['journal'])
    if journal in policy['journal_display_names']:
        result['journal'] = policy['journal_display_names'][journal]
    title = policy['title_display_names'].get(doi)
    if title:
        if record['title'] != title['source_title']:
            raise ValueError('Title display correction no longer matches its source')
        result['title'] = title['display_title']
    for field, evidence in policy['supplemental_bibliographic_fields'].get(doi, {}).items():
        source = root / evidence['source_path']
        if hashlib.sha256(source.read_bytes()).hexdigest() != evidence['source_sha256']:
            raise ValueError('Supplemental bibliography source digest mismatch')
        if evidence.get('source_format') == 'jats_xml':
            data = ET.parse(source).getroot()
            def resolve_xpath(xpath):
                prefix = '/' + data.tag
                if not xpath.startswith(prefix + '/'):
                    raise ValueError('Supplemental bibliography XPath root mismatch')
                node = data.find('.' + xpath[len(prefix):])
                if node is None:
                    raise ValueError('Supplemental bibliography XPath absent')
                return _text(node)
            identity = resolve_xpath(evidence['identity_xpath'])
            actual = resolve_xpath(evidence['xpath'])
        else:
            data = json.loads(source.read_text(encoding='utf-8'))
            def resolve(pointer):
                item = data
                for key in pointer.strip('/').split('/'):
                    key = key.replace('~1', '/').replace('~0', '~')
                    item = item[int(key)] if isinstance(item, list) else item[key]
                return item
            identity = resolve(evidence['identity_pointer'])
            actual = resolve(evidence['json_pointer'])
        if identity.lower() != doi:
            raise ValueError('Supplemental bibliography DOI identity mismatch')
        if actual != evidence['value']:
            raise ValueError('Supplemental bibliography field mismatch')
        result[field] = actual
    return result


def format_reference(record: dict, root: Path | None = None, policy_path: Path | None = None) -> str:
    fields = source_fields(record, root) if root is not None else {}
    display = display_corrections(record, root, policy_path)
    # Preserve verified title, year and journal choice (including declared print
    # versus online dates). Source fields supply names and missing locator fields.
    authors = fields.get("authors") or record.get("authors", [])
    title = " ".join(str(display.get('title', record["title"])).split()).rstrip(".")
    journal = " ".join(str(display.get('journal', record["journal"])).split()).rstrip(".")
    year = record.get("year", record.get("shortlist_year"))
    if year is None:
        raise ValueError("Verified publication year unavailable")
    volume = display.get('volume') or record.get("volume") or fields.get("volume") or ""
    pages = display.get('pages') or record.get("pages") or fields.get("pages") or record.get("article_number") or fields.get("article_number") or ""
    pages = str(pages).replace("-", "–")
    author_text = format_authors(authors)
    terminator = "" if title.endswith(('?', '!')) else "."
    beginning = (author_text + " " if author_text else "") + markdown_literal(title) + terminator
    locator = (f" **{volume}**" if volume else "") + (f", {pages}" if pages else "")
    return f"{beginning} *{markdown_literal(journal)}*{locator} ({year}). {normalize_doi(record['doi'])}"


def render_verified_inventory(methods: list[dict], root: Path, policy_path: Path | None = None) -> str:
    rows = ["# Verified methodology and reporting references", "",
            "Inventory identifiers below are independent of main-text citation numbers. Bibliographic fields are rendered from archived official API metadata; usage notes do not independently verify theorem claims.", ""]
    for record in sorted(methods, key=lambda r: (r["category"], r["reference_id"])):
        rows += [f"## {record['reference_id']}", "", format_reference(record, root, policy_path), "",
                 f"Intended context: {record['usage_context']}", "",
                 f"Metadata evidence: `{record['source_response_path']}`; SHA-256 `{record['source_sha256']}`.", ""]
    return "\n".join(rows)


def render_supplementary_catalogue(candidates: list[dict], empirical: dict, root: Path, policy_path: Path | None = None, retained_entries: dict | None = None) -> tuple[str, list[dict]]:
    rows = ["# Supplementary study reference catalogue", "",
            "References [S1]–[S53] identify studies in the supplementary registries and are separate from main-text reference numbers. Audit completion is recorded in M1, rather than inferred from inclusion in this bibliography.", ""]
    mapping = []
    for i, candidate in enumerate(candidates, 1):
        pm = candidate["pmcid"]
        record = empirical.get(pm, candidate)
        entry = (retained_entries or {}).get((pm, i))
        if entry is None:
            entry = format_reference(record, root if pm in empirical else None, policy_path)
        rows += [f"[S{i}] {entry}", ""]
        mapping.append({"supplementary_reference": f"S{i}", "pmcid": pm, "doi": record["doi"],
                        "structured_author_metadata_available": bool(record.get("authors")),
                        "source_path": record.get("source_path", "Data/M1_candidate_registry_53.json")})
    return "\n".join(rows), mapping
