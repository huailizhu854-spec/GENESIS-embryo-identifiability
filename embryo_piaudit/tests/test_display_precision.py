"""Display rounding must not erase the direction of an exact nonzero bound."""
from fractions import Fraction
from embryo_piaudit.types import format_fraction_pp, fraction_to_dict


def test_small_negative_endpoint_is_not_unsigned_zero():
    value = Fraction(-1821, 67294426)
    assert format_fraction_pp(value) == "-0.003"
    result = fraction_to_dict(value)
    assert result["proportion_rational"] == "-1821/67294426"
    assert result["pp_rounded"].startswith("-")


def test_nonzero_sign_survives_both_directions_and_true_zero():
    for sign in (-1, 1):
        shown = format_fraction_pp(Fraction(sign, 10**30))
        assert shown.startswith("-" if sign < 0 else "+")
    assert format_fraction_pp(Fraction(0)) == "0.00"
    assert format_fraction_pp(Fraction(1, 100)) == "+1.00"
