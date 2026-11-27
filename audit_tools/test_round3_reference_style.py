"""Reference-format regression checks; no bibliographic identity is fabricated."""
import importlib.util
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("reference_style", ROOT / "scripts/reference_style.py")
STYLE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(STYLE)


def test_uppercase_names_and_existing_initials():
    assert STYLE.format_author({"given": "DAVID S.", "family": "LEE"}) == "Lee, D. S."
    assert STYLE.format_author({"given": "DONALD B.", "family": "RUBIN"}) == "Rubin, D. B."
    assert STYLE.format_author({"given": "PAUL R.", "family": "ROSENBAUM"}) == "Rosenbaum, P. R."
    assert STYLE.format_author("van der Weijden VA") == "van der Weijden, V. A."
    assert STYLE.format_author({"given": "Jin-Xin", "family": "Li"}) == "Li, J.-X."


def test_threshold_is_five_and_doi_form_is_uniform():
    authors = [{"family": "Example", "given": "A."}] * 6
    assert STYLE.format_authors(authors) == "Example, A. et al."
    assert "et al." not in STYLE.format_authors(authors[:5])
    assert STYLE.format_authors(authors[:5]).count("Example") == 5
    assert STYLE.normalize_doi("doi:10.1007/bf03009203") == "https://doi.org/10.1007/bf03009203"


def test_main_citation_scope_remains_closed_and_metadata_identity_unchanged():
    methods = {r["reference_id"]: r for r in json.loads((ROOT / "References/methods_verified.json").read_text())}
    empirical = json.loads((ROOT / "References/empirical_verified.json").read_text())
    references = {**methods, **empirical}
    template = (ROOT / "Manuscript/manuscript_template.md").read_text().split("## References", 1)[0]
    keys = []
    for match in re.finditer(r"\[@([A-Za-z0-9_;]+)\]", template):
        for key in match.group(1).split(";"):
            if key not in keys:
                keys.append(key)
    assert keys
    assert len([k for k in keys if k in methods]) >= 25
    assert len(keys) == len(set(keys))
    for key in keys:
        record = references[key]
        before = json.dumps(record, sort_keys=True)
        text = STYLE.format_reference(record, ROOT)
        assert json.dumps(record, sort_keys=True) == before
        assert text.count("https://doi.org/") == 1
        assert "doi:" not in text
        assert record["doi"] in text
        if "*" in record["title"]:
            declared = STYLE.display_corrections(record, ROOT)
            display_title = declared.get('title', record['title']).rstrip('.')
            assert STYLE.markdown_literal(display_title) in text
            if '*' in display_title:
                assert "\\*" in text
            else:
                assert '\\*' not in text
        assert not any(name in text for name in ("DAVID S. LEE", "DONALD B. RUBIN", "PAUL R. ROSENBAUM"))


def test_supplementary_numbers_separate_and_contiguous():
    candidates = json.loads((ROOT / "Data/M1_candidate_registry_53.json").read_text())
    empirical = json.loads((ROOT / "References/empirical_verified.json").read_text())
    text, mapping = STYLE.render_supplementary_catalogue(candidates, empirical, ROOT)
    numbers = [int(n) for n in re.findall(r"^\[S(\d+)\]", text, re.M)]
    assert numbers == list(range(1, len(candidates) + 1))
    assert len(mapping) == len(candidates)
    assert not re.search(r"^\[\d+\]", text, re.M)
    assert not re.search(r"\bdoi:", text)


def test_unrecognized_names_require_explicit_metadata():
    import pytest
    with pytest.raises(ValueError, match="structured metadata required"):
        STYLE.format_author("Unstructured arbitrary author")


def test_author_requested_display_cleanup_uses_verified_metadata():
    methods = {r['reference_id']: r for r in json.loads((ROOT / 'References/methods_verified.json').read_text())}
    empirical = json.loads((ROOT / 'References/empirical_verified.json').read_text())
    for key in ('M29', 'M17'):
        assert '?.' not in STYLE.format_reference(methods[key], ROOT)
    for key in ('PMC11213519', 'PMC9527461', 'PMC12769442', 'PMC11629973'):
        text = STYLE.format_reference(empirical[key], ROOT)
        assert '(Oxford, England)' not in text
        assert '(Cambridge, England)' not in text
    assert '*BMJ* **372**, n71 (2021)' in STYLE.format_reference(methods['M22'], ROOT)
    assert 'Rates.' in STYLE.format_reference(methods['M34'], ROOT)
    assert 'Rates\\*' not in STYLE.format_reference(methods['M34'], ROOT)
    assert methods['M34']['title'].endswith('*')  # Raw metadata is preserved.
    assert '**48**, 103654 (2024)' in STYLE.format_reference(empirical['PMC11139661'], ROOT)
    assert ', None (' not in STYLE.format_reference(empirical['PMC11139661'], ROOT)
    assert ':None.' in empirical['PMC11139661']['citation']  # Raw source placeholder is preserved.
