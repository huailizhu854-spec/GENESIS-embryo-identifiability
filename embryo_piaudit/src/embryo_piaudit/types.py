"""Core exact rational types, direction classification, and deterministic rounding."""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal, ROUND_HALF_UP
from enum import Enum
from fractions import Fraction
from typing import Any


class DirectionStatus(str, Enum):
    """Finite-cohort sign identification status of an interval hull."""

    STRICTLY_POSITIVE = "strictly_positive"
    STRICTLY_NEGATIVE = "strictly_negative"
    UNIDENTIFIED_SPANS_ZERO = "unidentified_spans_zero"
    NON_NEGATIVE_TOUCHES_ZERO = "non_negative_touches_zero"
    NON_POSITIVE_TOUCHES_ZERO = "non_positive_touches_zero"
    IDENTICALLY_ZERO = "identically_zero"


def ensure_strict_nonneg_int(value: Any, name: str) -> int:
    """Validate that value is an exact Python int (not bool/float) >= 0."""
    if isinstance(value, bool) or not isinstance(value, int):
        raise TypeError(f"{name} must be an integer, got {type(value).__name__}")
    if value < 0:
        raise ValueError(f"{name} must be non-negative, got {value}")
    return value


def round_fraction_decimal(value: Fraction, digits: int = 2) -> Decimal:
    """Deterministically round an exact Fraction to `digits` decimal places (ROUND_HALF_UP).

    Uses exact integer scaling `abs(num) * 10**(digits + 2)` to avoid any binary
    floating-point conversion prior to rounding.
    """
    if not isinstance(value, Fraction):
        value = Fraction(value)
    sign = -1 if value < 0 else 1
    num = abs(value.numerator)
    den = value.denominator
    scale = 10**digits
    quotient, remainder = divmod(num * scale, den)
    if 2 * remainder >= den:
        quotient += 1
    dec = Decimal(sign * quotient).scaleb(-digits)
    quant = Decimal(1).scaleb(-digits)
    return dec.quantize(quant, rounding=ROUND_HALF_UP)


def format_fraction_pp(
    prop_or_pp: Fraction,
    *,
    is_proportion: bool = True,
    digits: int = 2,
    signed: bool = True,
) -> str:
    """Format an exact Fraction as percentage points (multiplying proportion by 100 first)."""
    pp = prop_or_pp * 100 if is_proportion else prop_or_pp
    dec = round_fraction_decimal(pp, digits=digits)
    if dec == Decimal(0) and pp != 0:
        # Preserve the direction of every nonzero exact endpoint. Increase the
        # displayed precision when practical; exceptionally small values retain
        # an explicit signed zero and the exact rational remains authoritative.
        shown_digits = max(digits + 1, 3)
        while shown_digits <= max(digits + 4, 6):
            finer = round_fraction_decimal(pp, digits=shown_digits)
            if finer != 0:
                prefix = "+" if signed and pp > 0 else ""
                return f"{prefix}{finer:.{shown_digits}f}"
            shown_digits += 1
        prefix = "-" if pp < 0 else ("+" if signed else "")
        return f"{prefix}{Decimal(0):.{max(digits + 4, 6)}f}"
    if pp == 0:
        return f"{Decimal(0):.{digits}f}"
    prefix = "+" if (signed and pp > 0) else ""
    return f"{prefix}{dec:.{digits}f}"


def classify_direction(lower: Fraction, upper: Fraction) -> DirectionStatus:
    """Classify sign identification of an interval hull [lower, upper]."""
    if lower > upper:
        raise ValueError(f"Invalid interval hull: lower {lower} > upper {upper}")
    if lower > 0:
        return DirectionStatus.STRICTLY_POSITIVE
    if upper < 0:
        return DirectionStatus.STRICTLY_NEGATIVE
    if lower < 0 and upper > 0:
        return DirectionStatus.UNIDENTIFIED_SPANS_ZERO
    if lower == 0 and upper == 0:
        return DirectionStatus.IDENTICALLY_ZERO
    if lower == 0 and upper > 0:
        return DirectionStatus.NON_NEGATIVE_TOUCHES_ZERO
    return DirectionStatus.NON_POSITIVE_TOUCHES_ZERO


def fraction_to_dict(
    prop: Fraction,
    *,
    digits: int = 2,
    signed_pp: bool = True,
) -> dict[str, Any]:
    """Serialize an exact proportion Fraction with both rational and percentage-point views."""
    pp = prop * 100
    return {
        "proportion_rational": f"{prop.numerator}/{prop.denominator}",
        "pp_rational": f"{pp.numerator}/{pp.denominator}",
        "pp_float": float(pp),
        "pp_rounded": format_fraction_pp(prop, is_proportion=True, digits=digits, signed=signed_pp),
    }


@dataclass(frozen=True)
class IntervalHull:
    """Exact rational identification interval hull for a proportion contrast."""

    lower_prop: Fraction
    upper_prop: Fraction
    witness_min: dict[str, Any]
    witness_max: dict[str, Any]

    @property
    def lower_pp(self) -> Fraction:
        return self.lower_prop * 100

    @property
    def upper_pp(self) -> Fraction:
        return self.upper_prop * 100

    @property
    def width_prop(self) -> Fraction:
        return self.upper_prop - self.lower_prop

    @property
    def width_pp(self) -> Fraction:
        return (self.upper_prop - self.lower_prop) * 100

    @property
    def direction(self) -> DirectionStatus:
        return classify_direction(self.lower_prop, self.upper_prop)

    @property
    def direction_identified(self) -> bool:
        return self.direction in (
            DirectionStatus.STRICTLY_POSITIVE,
            DirectionStatus.STRICTLY_NEGATIVE,
        )

    def to_dict(self, *, digits: int = 2) -> dict[str, Any]:
        return {
            "lower": fraction_to_dict(self.lower_prop, digits=digits, signed_pp=True),
            "upper": fraction_to_dict(self.upper_prop, digits=digits, signed_pp=True),
            "width_pp_rational": f"{self.width_pp.numerator}/{self.width_pp.denominator}",
            "width_pp_rounded": format_fraction_pp(
                self.width_prop, is_proportion=True, digits=digits, signed=False
            ),
            "direction": self.direction.value,
            "direction_identified": self.direction_identified,
            "witness_min": self.witness_min,
            "witness_max": self.witness_max,
        }
