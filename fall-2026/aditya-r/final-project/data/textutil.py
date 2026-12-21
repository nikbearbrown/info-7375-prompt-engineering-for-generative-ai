"""Shared text normalization for leakage checks and the keyword baseline (gates.md section 5.4).

normalize: Unicode NFKC, curly quotes to straight, casefold, collapse whitespace, strip trailing
.!? -- the definitions Aditya approved for the leakage checks on 2026-12-17.
"""

from __future__ import annotations

import re
import unicodedata

_QUOTES = {"‘": "'", "’": "'", "“": '"', "”": '"'}
WORD = re.compile(r"[a-z0-9']+")


def normalize(text: str) -> str:
    t = unicodedata.normalize("NFKC", text)
    for a, b in _QUOTES.items():
        t = t.replace(a, b)
    t = " ".join(t.casefold().split())
    return t.rstrip(".!?").rstrip()


def words(text: str) -> frozenset[str]:
    return frozenset(WORD.findall(normalize(text)))


def jaccard(a: frozenset[str], b: frozenset[str]) -> float:
    if not a or not b:
        return 0.0
    return len(a & b) / len(a | b)
