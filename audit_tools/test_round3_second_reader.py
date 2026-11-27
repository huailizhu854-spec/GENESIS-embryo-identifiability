"""Adversarial integer boundary tests for the independent replay reader."""
import sys
from pathlib import Path
import pytest
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from review_round3_sources import SecondReader

class TextReader(SecondReader):
    def __init__(self, text): self.text = text
    def variants(self, source, formula=False): return [self.text]

def read(text, pattern):
    return TextReader(text).integer({"mode":"regex_integer", "pattern":pattern, "group":1})

def test_table_newline_is_not_numeric_adjacency():
    assert read("3\n119", r"(119)") == 119

def test_exact_grouped_integer():
    assert read("cells 1,198", r"cells (1,198)") == 1198

def test_integer_decimal_zero_suffix_is_supported():
    assert read("12.0 embryos", r"(12)") == 12

@pytest.mark.parametrize("text,pattern", [
    ("312", r"(12)"), ("12.3", r"(12)"),
    ("12.001", r"(12)"), ("12%", r"(12)"),
    ("12.0 percent", r"(12)"), ("312", r"(31)"),
    ("1,198", r"(198)"), ("alone", r"(one)"),
])
def test_reject_partial_numbers_and_percentages(text, pattern):
    with pytest.raises(ValueError): read(text, pattern)

def test_reject_ambiguous_multiple_matches():
    with pytest.raises(ValueError): read("12 12", r"(12)")
