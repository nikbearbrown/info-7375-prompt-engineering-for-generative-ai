"""Grounding check: numbers in an answer that are in no tool result. Pure code, no model.

Used in two places:
- evals/grading.py (the `grounded` eval check), and
- loop.py, after each final answer (the recovery in docs/final-project/controlled-failure.md).

Check decimals, comma groups and whole amounts with currency or percent markers.
Unmarked integers can be dates, ranks or counts. This check cannot verify attribution.
"""

from __future__ import annotations

import json
import re
from decimal import ROUND_DOWN, ROUND_HALF_UP, Decimal, InvalidOperation
from typing import Any, Iterable

from .tools import QUOTE_AMOUNTS

_DEC = re.compile(r"^-?[0-9]+(\.[0-9]+)?$")
_NUMBER = r"-?(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)?"
_CURRENCY = r"(?:[$€£₹₱₦₺¥]|\b(?:USD[CT]?|MXN|INR|PHP|NGN|TRY|DOP|BRL|GTQ|IDR|ARS|GBP|EUR|dollars?|pesos?|rupees?)\b)"
_NUM_IN_TEXT = re.compile(
    rf"{_CURRENCY}\s*(?P<prefix>{_NUMBER})"
    rf"|(?<![\w.:-])(?P<suffix>{_NUMBER})(?=\s*(?:%|percent\b|{_CURRENCY}))"
    r"|(?<![\w.])-?\d{1,3}(?:,\d{3})+(?:\.\d+)?|(?<![\w.:-])-?\d+\.\d+", re.I)
_ANY_NUM = re.compile(_NUMBER)
_PERCENT = re.compile(r"\s*(?:%|percent\b)", re.I)
_PERCENT_VALUE = re.compile(rf"({_NUMBER})\s*(?:%|percent\b)", re.I)


def _numbers(text: str) -> set[Decimal]:
    return {Decimal(m.replace(",", "")) for m in _ANY_NUM.findall(text)}


def _values(obj: Any, out: set[Decimal], percentages: set[Decimal]) -> None:
    if isinstance(obj, str) and _DEC.match(obj):
        out.add(Decimal(obj))
    elif isinstance(obj, (int, float)) and not isinstance(obj, bool):
        out.add(Decimal(str(obj)))
    elif isinstance(obj, dict):
        for key, v in obj.items():
            if key.endswith(("_pct", "_percent")):
                _values(v, percentages, percentages)
            _values(v, out, percentages)
    elif isinstance(obj, list):
        for v in obj:
            _values(v, out, percentages)


def unmatched(text: str, results: Iterable[str], error_texts: Iterable[str] = (),
              other_texts: Iterable[str] = ()) -> list[str]:
    """Financial numbers in `text` not found in the known values.

    results: tool results (JSON text). error_texts: tool error results (plain text from our code; it can
    quote API values). other_texts: the user's own words. Each number matches a known value if it equals
    it after rounding (half up or down) to the same number of decimals.
    """
    known: set[Decimal] = set()
    percentages: set[Decimal] = set()
    for r in results:
        try:
            _values(json.loads(r), known, percentages)
        except ValueError:
            known |= _numbers(r)
    for t in list(error_texts) + list(other_texts):
        known |= _numbers(t)
        percentages.update(Decimal(v.replace(",", "")) for v in _PERCENT_VALUE.findall(t))
    # The amount list is in the tool descriptions, so the model may repeat it.
    known |= {Decimal(x) for x in QUOTE_AMOUNTS}
    known |= {abs(v) for v in known}
    bad = []
    for match in _NUM_IN_TEXT.finditer(text):
        raw = match["prefix"] or match["suffix"] or match.group()
        try:
            n = Decimal(raw.replace(",", ""))
        except InvalidOperation:
            continue
        q = Decimal(1).scaleb(n.as_tuple().exponent)
        # A rank, timestamp or supported send amount cannot justify a percent claim.
        candidates = percentages if _PERCENT.match(text, match.end()) else known
        if not any(_matches(v, n, q) for v in candidates):
            bad.append(raw)
    return bad


def _matches(value: Decimal, number: Decimal, quantum: Decimal) -> bool:
    try:
        return any(value.quantize(quantum, rounding) in (number, abs(number))
                   for rounding in (ROUND_HALF_UP, ROUND_DOWN))
    except InvalidOperation:
        return False
