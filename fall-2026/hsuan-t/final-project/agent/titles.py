"""Title normalization and target-role matching for rule step 1 (D22 strict, D23).

Why it exists: step 1 is strict (the title must name a role the user wrote), so the same job
written three ways ("Backend", "Back-End", "Sr. SWE") must read the same way, or strict turns into
"cut by spelling". Done in code, not by Claude: the prefilter runs on about 2,200 titles before
any Claude call (the budget is 40), and a fixed table always gives the same answer, so the
evaluation can be rerun.

How: words() lowercases and splits at every non-letter/digit ("Back-End" -> back, end); each word
found in data/title_abbreviations.json is replaced by its long form ("sr" -> senior, "backend" ->
back end). The same is done to every target role and banned word, so both sides meet in one form.
A phrase matches when all its words are in the title, in any order ("Engineer, Platform").
"""

import json
from pathlib import Path

from .words import words

DATA = Path(__file__).resolve().parent.parent / "data"


def _abbreviations() -> dict[str, list[str]]:
    raw = json.loads((DATA / "title_abbreviations.json").read_text())
    return {k: words(v) for k, v in raw.items() if not k.startswith("_")}


_ABBR = _abbreviations()


def normalize(text: str) -> list[str]:
    out = []
    for w in words(text):
        out += _ABBR.get(w, [w])
    return out


def names(title: str, phrase: str) -> bool:
    """True when every word of the normalized phrase is in the normalized title."""
    t, p = set(normalize(title)), normalize(phrase)
    return bool(p) and all(w in t for w in p)


def first_match(title: str, phrases: list[str]) -> str | None:
    return next((ph for ph in phrases if names(title, ph)), None)


def load_catalog() -> dict[str, list[str]]:
    raw = json.loads((DATA / "role_catalog.json").read_text())
    return {k: v for k, v in raw.items() if not k.startswith("_")}
