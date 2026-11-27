"""Complete thousands-separated integer literals are allowed; partial tokens are not."""
import sys
from pathlib import Path
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from source_evidence import replay_count


def mapping(tmp_path, text, pattern):
    (tmp_path / "source.xml").write_text("<article><p>" + text + "</p></article>")
    return {"field": "/n", "mode": "literal_regex", "format": "jats_xml",
            "source_path": "source.xml", "xpath": "/article[1]/p[1]",
            "group": 1, "pattern": pattern}


def test_full_thousands_token(tmp_path):
    m = mapping(tmp_path, "n = 19,082 participants", r"n = ([\d,]+)")
    assert replay_count(m, tmp_path) == 19082


def test_punctuation_comma_is_not_a_thousands_suffix(tmp_path):
    assert replay_count(mapping(tmp_path, "n = 12, with complete outcomes", r"n = (\d+)"), tmp_path) == 12


def test_explicit_cardinal_word_is_a_direct_integer(tmp_path):
    assert replay_count(mapping(tmp_path, "nine lines from 23 embryos", r"(nine) lines from 23 embryos"), tmp_path) == 9


def test_frozen_unicode_whitespace_contract(tmp_path):
    assert replay_count(mapping(tmp_path, "n\u2009=\u2009202", r"n = (\d+)"), tmp_path) == 202


def test_legacy_selector_must_be_unique(tmp_path):
    from source_evidence import resolve_xpath_1based, read_xml
    m = mapping(tmp_path, "n = 12", r"n = (\d+)")
    m['xpath'] = './/p'
    assert replay_count(m, tmp_path) == 12
    (tmp_path/'source.xml').write_text('<article><p>n = 12</p><p>n = 13</p></article>')
    with pytest.raises(ValueError, match='exactly one'):
        resolve_xpath_1based(read_xml(tmp_path/'source.xml'), './/p')


def test_repeated_regex_capture_is_not_silently_first_selected(tmp_path):
    with pytest.raises(ValueError, match='exactly once'):
        replay_count(mapping(tmp_path, 'n = 12 and n = 14', r'n = (\d+)'), tmp_path)


@pytest.mark.parametrize("text,pattern", [("nineteen embryos",r"(nine)"),("nine percent",r"(nine)"),("ninecells",r"(nine)")])
def test_cardinal_partial_word_or_percentage_rejected(tmp_path,text,pattern):
    with pytest.raises(ValueError):replay_count(mapping(tmp_path,text,pattern),tmp_path)


@pytest.mark.parametrize("text,pattern", [
    ("n = 19,082", r"n = (19)"), ("n = 19,082", r",(082)"),
    ("n = 19,82", r"n = ([\d,]+)"), ("n = 10.5", r"n = (10)"),
    ("n = 10%", r"n = (10)"), ("n = 10,000%", r"n = ([\d,]+)"),
])
def test_malformed_truncated_or_percentage_token_rejected(tmp_path, text, pattern):
    with pytest.raises(ValueError):
        replay_count(mapping(tmp_path, text, pattern), tmp_path)
