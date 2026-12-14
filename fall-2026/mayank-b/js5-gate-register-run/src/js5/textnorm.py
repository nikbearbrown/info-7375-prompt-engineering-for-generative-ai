"""One normalization, used on both sides of every comparison in S7 (PLAN.md §3, review C5)."""
from __future__ import annotations

import html
import re
import unicodedata

DASHES = "‐‑‒–—―−﹘﹣－"
QUOTES = {"‘": "'", "’": "'", "‚": "'", "‛": "'", "′": "'",
          "“": '"', "”": '"', "„": '"', "″": '"'}


def norm(s: str | None) -> str:
    s = html.unescape(html.unescape(s or ""))
    s = unicodedata.normalize("NFKC", s)
    s = "".join("-" if c in DASHES else QUOTES.get(c, c) for c in s)
    s = re.sub(r"\s*-\s*", " - ", s)          # "$1 —$2" and "$1-$2" compare equal
    s = re.sub(r"\s+", " ", s).strip()
    return s.casefold()


def find_quote(text: str, quote: str) -> int:
    """Offset of the normalized quote in the normalized text, or -1. An empty quote is never found."""
    q = norm(quote).strip(" .\"'")
    if len(q) < 8:
        return -1
    return norm(text).find(q)
