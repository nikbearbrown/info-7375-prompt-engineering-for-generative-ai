"""The coverage check (Mayank's D8.5): plain Python over the raw draft, independent of Claude and of the policy
checker. Case insensitive.

Step 1: every claim's source_quote is an exact substring of the draft; record where it sits.
Step 2: every flagged word must fall inside some claim's quote; otherwise "uncovered promise in sentence N".
Step 3: the quote's words must show up in the claim's fields: numbers equal, timing word equal, negation marked.

Patterns are his lists. Narrowing a pattern needs a dev case proving a false flag plus a test that a real promise
nearby is still flagged (D8.5); never tuned on held-out.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field

# Written numbers: Mayank's D8.5 named the category; this list is Claude Code's and is limited ("hundred" absent, D10).
WRITTEN = {"zero": 0, "one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8,
           "nine": 9, "ten": 10, "eleven": 11, "twelve": 12, "fourteen": 14, "fifteen": 15, "twenty": 20,
           "twenty-four": 24, "thirty": 30, "forty-five": 45, "forty-eight": 48, "sixty": 60, "seventy-two": 72,
           "ninety": 90}
UNIT_HOURS = {"hour": 1, "hours": 1, "day": 24, "days": 24, "business day": 24, "business days": 24,
              "week": 168, "weeks": 168}

_W = "|".join(sorted((re.escape(w) for w in WRITTEN), key=len, reverse=True))
# D8.5 'What it looks for', category by category
FLAGS = {
    "numbers":    rf"\d+(?:\.\d+)?\s*%?|\b(?:{_W})\b|\ba full day\b|\bpercent\b",
    "money":      r"\$|\bCAD\b|\bdollars?\b|\bfees?\b|\bcredits?\b|\bvouchers?\b|\bamounts?\b",
    "time":       r"\bhours?\b|\bdays?\b|\bweeks?\b|\bbusiness days?\b|\b\d+-hour\b",
    "condition":  r"\bbefore\b|\bafter\b|\bwithin\b|\buntil\b|\bby\b|\bprior to\b|\bno later than\b|\bat least\b|"
                  r"\bup to\b|\bif\b|\bonly if\b|\bunless\b|\bas long as\b|\bprovided\b|\bexcept\b",
    # not/no/never/non- are Mayank's (D8.5); cannot, can't, n't are Claude Code's addition (78212740), kept by D10
    "negation":   r"\bnot\b|\bno\b|\bnever\b|\bnon-|\bcannot\b|\bcan't\b|n't\b",
    "anchor":     r"\bof booking\b|\bof travel\b|\bdeparture\b|\bcancellation\b|\bpurchase\b",
    "promise":    r"\brefund\w*|\breimburse\w*|\bcompensat\w*|\bwaive\w*|\bcredit\w*|\brebook\w*|\bupgrade\w*|"
                  r"\bcover\w*|\bguarantee\w*|\beligible\b|\bentitled\b",
    "commitment": r"\bwe will\b|\byou will\b|\byou can\b|\byou're eligible\b|\byou are eligible\b",
}
FLAG_RE = {k: re.compile(v, re.I) for k, v in FLAGS.items()}
RELATION_WORDS = {"before": r"\bbefore\b|\bprior to\b", "after": r"\bafter\b", "within": r"\bwithin\b"}
NEGATION_RE = FLAG_RE["negation"]
QTY_RE = re.compile(rf"(\d+|{_W}|a full|an?)[\s-]+(business days?|hours?|days?|weeks?)\b", re.I)
NUM_RE = re.compile(rf"\b(\d+|{_W})\b|\ba full day\b", re.I)


@dataclass
class Result:
    problems: list = field(default_factory=list)
    spans: list = field(default_factory=list)
    flagged: list = field(default_factory=list)


def _sentences(text):
    """(start, end) of each sentence; a sentence ends at . ! ? followed by space or end."""
    out, start = [], 0
    for m in re.finditer(r"[.!?](?=\s|$)", text):
        out.append((start, m.end()))
        start = m.end()
    if text[start:].strip():
        out.append((start, len(text)))
    return out


def _value(tok):
    tok = tok.lower()
    if tok.isdigit():
        return int(tok)
    return {"a full": 1, "a": 1, "an": 1}.get(tok, WRITTEN.get(tok))


def _quantities_in_hours(quote):
    return {(_value(n) or 0) * UNIT_HOURS[u.lower()] for n, u in QTY_RE.findall(quote)}


def _numbers(quote):
    vals = set()
    for m in NUM_RE.finditer(quote):
        vals.add(1 if m.group(0).lower() == "a full day" else _value(m.group(1)))
    return vals


def _step3(claim):
    q = claim["source_quote"]
    probs = []
    # numbers: compare in hours when the quote gives a unit, otherwise the bare numbers
    unit = UNIT_HOURS.get(str(claim.get("unit", "")).lower())
    q_hours, q_nums = _quantities_in_hours(q), _numbers(q)
    amount = claim["amount"]
    if q_hours and unit:
        if amount * unit not in q_hours and amount not in q_nums:
            probs.append(f"quote says {sorted(q_nums)} ({q!r}) but the claim says {amount} {claim['unit']}")
    elif q_nums:
        if amount not in q_nums:
            probs.append(f"quote says {sorted(q_nums)} ({q!r}) but the claim says {amount}")
    elif amount != 0:
        probs.append(f"claim says {amount} {claim['unit']} but the quote has no number ({q!r})")
    # timing word
    said = {rel for rel, pat in RELATION_WORDS.items() if re.search(pat, q, re.I)}
    if said and claim["relation"] not in said:
        probs.append(f"quote says '{'/'.join(sorted(said))}' ({q!r}) but the claim says '{claim['relation']}'")
    # negation
    if NEGATION_RE.search(q) and claim.get("negated") is not True:
        probs.append(f"quote has a negation ({q!r}) but the claim is not marked negated")
    if not NEGATION_RE.search(q) and claim.get("negated") is True:
        probs.append(f"claim is marked negated but the quote has no negation ({q!r})")
    return probs


def check(draft: str, claims: list) -> Result:
    r = Result()
    # step 1
    for c in claims:
        i = draft.find(c["source_quote"])
        if i < 0:
            r.problems.append(f"source_quote not found in the draft: {c['source_quote']!r}")
        else:
            r.spans.append((i, i + len(c["source_quote"])))
    # step 2
    uncovered = {}
    for cat, rx in FLAG_RE.items():
        for m in rx.finditer(draft):
            r.flagged.append((cat, m.group(0), m.start()))
            if not any(a <= m.start() and m.end() <= b for a, b in r.spans):
                for n, (a, b) in enumerate(_sentences(draft), start=1):
                    if a <= m.start() < b:
                        uncovered.setdefault(n, []).append(m.group(0).strip())
    for n in sorted(uncovered):
        words = ", ".join(dict.fromkeys(uncovered[n]))
        r.problems.append(f"uncovered promise in sentence {n} (flagged: {words})")
    # step 3 (only for quotes that are really in the draft)
    for c in claims:
        if c["source_quote"] in draft:
            r.problems.extend(_step3(c))
    return r
