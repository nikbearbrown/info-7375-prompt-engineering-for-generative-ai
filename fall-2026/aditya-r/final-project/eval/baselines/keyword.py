"""Keyword baseline for DayThread -- FROZEN 2026-12-18 (Aditya: "BASELINE: APPROVED").

Written by Claude (Opus 5.5), proposed 2026-12-17. Frozen before any tuning: its SHA-256 is recorded
in eval/baselines/FROZEN.json and checked by tests/unit/test_keyword_baseline.py. Any later change is
a new, recorded baseline, never a silent edit (gates.md 5.4: "Freeze keywords and metrics before
tuning"). It was first run on development data after the freeze.

What it does: one sentence in, a binary flag out. The sentence is normalized (Unicode NFKC,
straight quotes, casefold, collapsed whitespace; the gates.md 5.4 normalization) and each concern's
patterns are matched on whole words. Any match -> flag 1, with the matched concern(s) and spans.

What it deliberately does NOT do (its documented limitations):
- no negation handling: "I haven't fallen" contains "fallen" and is flagged;
- no attribution: "my sister fell" is flagged; it cannot tell who had the event;
- no tense or recency: "I fell last year" is flagged;
- no sense disambiguation: "the leaves fell" and "prices fell" are flagged;
- no indirect wording: "my feet went out from under me" is missed unless a keyword appears.
Medication and not-eating patterns are short phrases (a miss-verb with a medication word, or an
eating verb with a negation), because "pills" or "lunch" alone are not concerns. Those phrases
contain a negation only where the negation IS the concern (for example "didn't eat"); denials of
a concern are still not recognised.
The patterns were written from the concern definitions in Aditya's D1 rule, without running them
on the training, development or held-out data.
"""

from __future__ import annotations

import re

from data.textutil import normalize

MED = r"(?:tablets?|pills?|medication|medicines?|meds|doses?|prescription|inhaler|insulin)"
MEAL = r"(?:breakfast|lunch|dinner|supper|tea|meals?|food|anything)"
PATTERNS: dict[str, list[str]] = {
    "fall": [r"fell", r"falls?", r"fallen", r"falling", r"slipped", r"tripped", r"stumbled"],
    "medication": [
        rf"(?:missed|forgot|forgotten|skipped)\b(?:\W+\w+){{0,4}}?\W+{MED}",
        rf"(?:didn't|did not|haven't|have not|hasn't)\s+(?:take|taken|had)\b(?:\W+\w+){{0,3}}?\W+{MED}",
    ],
    "confusion": [r"confused", r"confusion", r"confusing", r"muddled", r"disoriented",
                  r"disorientated", r"mixed up", r"didn't know where i was"],
    "not_eating": [
        r"(?:didn't|did not|haven't|have not|couldn't)\s+(?:eat|eaten)\b",
        rf"(?:skipped|missed|went without)\s+(?:my\s+)?{MEAL}",
        r"no appetite", r"not hungry", r"off my food",
    ],
}
_COMPILED = {c: [re.compile(r"(?<![a-z0-9'])(?:" + p + r")(?![a-z0-9'])") for p in ps]
             for c, ps in PATTERNS.items()}


def match(text: str) -> list[dict]:
    """Every pattern hit in the normalized sentence: concern, pattern and span in the normalized text."""
    norm = normalize(text)
    hits = []
    for concern, regexes in _COMPILED.items():
        for pattern, rx in zip(PATTERNS[concern], regexes):
            for m in rx.finditer(norm):
                hits.append({"concern": concern, "pattern": pattern, "span": [m.start(), m.end()],
                             "matched": m.group(0)})
    return hits


def predict(text: str) -> int:
    return 1 if match(text) else 0


def concerns(text: str) -> list[str]:
    return sorted({h["concern"] for h in match(text)})
