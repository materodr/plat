"""Numbers as the user types and reads them, with three decimals."""

import math
import re

DECIMALS_I = 3
NUMBER_PATTERN_STR = r"[+-]?(\d+\.?\d*|\.\d+)([eE][+-]?\d+)?"


def rounded(value_f: float) -> float:
    """Round a number to three decimals (LLFR-00053, LLFR-00120).

    Inputs:
        value_f: a number, which can be infinite.
    Outputs: the rounded number, with 0 in place of -0.
    """
    return round(value_f, DECIMALS_I) + 0.0


def number_from_text(text_str: str, accepts_infinite_b: bool = False):
    """Read a number that the user typed.

    Inputs:
        text_str: the text.
        accepts_infinite_b: True to accept Inf and -Inf, in uppercase or
            lowercase letters (LLFR-00068).
    Outputs: the number rounded to three decimals (LLFR-00053,
        LLFR-00078), or None when the text isn't valid (LLFR-00052,
        LLFR-00069).
    """
    text_str = text_str.strip()
    if text_str.lower() in ("inf", "+inf", "-inf"):
        return float(text_str) if accepts_infinite_b else None
    if not re.fullmatch(NUMBER_PATTERN_STR, text_str, re.ASCII):
        return None
    value_f = float(text_str)
    return rounded(value_f) if math.isfinite(value_f) else None


def number_text(value_f) -> str:
    """Write a number for the user (LLFR-00066, LLFR-00067).

    Inputs:
        value_f: a number, which can be infinite, or None for none.
    Outputs: its text with at most three decimals, "Inf", "-Inf" or "".
    """
    if value_f is None:
        return ""
    if math.isinf(value_f):
        return "Inf" if value_f > 0 else "-Inf"
    return f"{rounded(value_f):.{DECIMALS_I}f}".rstrip("0").rstrip(".")
