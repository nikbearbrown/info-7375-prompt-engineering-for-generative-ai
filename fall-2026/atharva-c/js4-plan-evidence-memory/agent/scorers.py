"""The two scoring schemes used by the two workers (PLAN.md section 8).

Worker A, "rules-v1.2": my JS3 filter, unchanged (agent/filter.py judge()).
    Reads title, location and the full posting text.

Worker B, "title-loc-v1": title and location only; never reads the posting text.
    keep  iff  no seniority/intern word in the title (A's G1/G2 regexes),
               not every location part is outside the US (A's G3),
               the title has a role phrase (A's R1),
               and the title has no level numeral II or higher ("Engineer II", "III", "IV").

B shares four regexes with A on purpose of convenience, and that sharing is
itself a reason the two are NOT independent: any mistake in G1, G3 or R1 is
made by both. What differs is the evidence: B never sees years of experience,
skills or "new grad" in the text. See WORKERS.md for the measured overlap.
"""

from __future__ import annotations

import re

from agent import filter as F

LEVEL_II_PLUS = re.compile(r"\b(II|III|IV|V)\b")

A_NAME = "rules-v1.2"
B_NAME = "title-loc-v1"


def score_a(p: dict, skills: list[str]) -> dict:
    d = F.judge(p, skills)
    return {"keep": d["keep"], "score": d["score"], "gates": d["gates"], "rules": d["rules"],
            "years": d["years"], "reads": ["title", "location", "text"]}


def score_b(p: dict, skills: list[str] | None = None) -> dict:
    title = (p.get("title") or "").strip()
    reasons = []
    if F.G1.search(title):
        reasons.append("seniority word in title")
    if F.G2.search(title):
        reasons.append("intern word in title")
    if F.g3_rejects(F.location_parts(p.get("location"))):
        reasons.append("every location part outside US")
    if not F.R1.search(title):
        reasons.append("no role phrase in title")
    if LEVEL_II_PLUS.search(title):
        reasons.append("level II+ in title")
    return {"keep": not reasons, "score": None, "reasons": reasons or ["all title/location tests pass"],
            "reads": ["title", "location"]}
