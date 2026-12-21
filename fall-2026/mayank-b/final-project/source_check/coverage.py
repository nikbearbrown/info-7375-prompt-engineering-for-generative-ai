"""The coverage check (Mayank's D8.5): plain Python over the raw draft, independent of Claude and of the policy
checker. Case insensitive.

Step 1: every claim's source_quote is an exact substring of the draft; record where it sits.
Step 2: every flagged word must fall inside some claim's quote; otherwise "uncovered promise in sentence N".
Step 3: the quote's words must show up in the claim's fields: numbers equal, timing word equal, negation marked.
        Since D14 #2: the unit, anchor and topic are compared too; every number and unit in the quote has to map to a
        field; a quote with more promise words, numbers, conditions or money than one claim can hold is a problem.
        Every D14 change goes in the HOLD direction.
Since D14 #5: curly apostrophes are straightened before scanning (steps 2 and 3). Step 1 stays exact on the raw text.

Patterns are his lists. Narrowing a pattern needs a dev case proving a false flag plus a test that a real promise
nearby is still flagged (D8.5); never tuned on held-out.
"""
from __future__ import annotations

import re
import unicodedata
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
    # not/no/never/non- are Mayank's (D8.5); cannot, can't, n't are Claude Code's addition (78212740), kept by D10;
    # unavailable, unable, ineligible are Mayank's (D14 #5)
    "negation":   r"\bnot\b|\bno\b|\bnever\b|\bnon-|\bcannot\b|\bcan't\b|n't\b|\bunavailable\b|\bunable\b|"
                  r"\bineligible\b",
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
TIME_WORD_RE = re.compile(r"\bbusiness days?\b|\bhours?\b|\bdays?\b|\bweeks?\b", re.I)
MONEY_RE = re.compile(FLAGS["money"] + r"|%|\bpercent\b", re.I)
PROMISE_RE = re.compile(FLAGS["promise"] + "|" + FLAGS["commitment"], re.I)

# D14 #5: straighten curly apostrophes before scanning. U+2019 and U+2018 are his ("curly apostrophes"); U+02BC
# (modifier letter apostrophe) is Claude Code's addition. One character for one, so positions don't move.
APOSTROPHES = str.maketrans({"\u2019": "'", "\u2018": "'", "\u02bc": "'"})

# D14 #2 anchor and topic words. Mayank named WHAT is compared (unit, anchor, topic); these word lists are Claude
# Code's and are limited, like WRITTEN. A quote naming none of them is a problem (HOLD direction).
ANCHOR_WORDS = {
    "purchase": r"\bpurchas\w*|\bbuy(?:ing)?\b|\bbought\b",
    "booking":  r"\bbook(?:ing|ed)?\b",
    "travel":   r"\btravel\w*|\btrips?\b|\bflights?\b|\bdepart\w*|\bfly(?:ing)?\b",
}
ANCHOR_CLASS = {"purchase": "purchase", "booking": "booking", "travel": "travel", "trip": "travel",
                "departure": "travel", "flight": "travel"}
TOPIC_WORDS = {
    "refund request":    r"\brefund\w*",
    "bereavement fare":  r"\bbereavement\b",
    "free cancellation": r"\bcancel\w*",
}
# Relation words a claim's relation field can hold; any other condition word in a quote can't be held (D14 #2).
HELD_CONDITIONS = re.compile(r"before|after|within|prior to", re.I)


def normalize(text: str) -> str:
    return text.translate(APOSTROPHES)


def hidden_characters(text: str) -> list:
    """D14 #6: control characters other than a newline. EXTENSION (Claude Code's): invisible format characters
    (Unicode Cf, e.g. zero-width space, right-to-left override) count too. Returned escaped, e.g. ['\\r']."""
    out = []
    for ch in text:
        if ch != "\n" and unicodedata.category(ch) in ("Cc", "Cf"):
            esc = ch.encode("unicode_escape").decode("ascii")
            if esc not in out:
                out.append(esc)
    return out


def shown(text: str) -> str:
    """Text for a screen: every hidden character escaped, so nothing on screen differs from what is sent (D14 #6)."""
    return "".join(ch.encode("unicode_escape").decode("ascii")
                   if ch != "\n" and unicodedata.category(ch) in ("Cc", "Cf") else ch for ch in text)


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


def _classes(q, table):
    return {name for name, pat in table.items() if re.search(pat, q, re.I)}


def _step3(claim):
    q = normalize(claim["source_quote"])
    probs = []
    # numbers and units: every number and time word in the quote must map to the claim's amount and unit (D14 #2)
    unit = UNIT_HOURS.get(str(claim.get("unit", "")).lower())
    qty = QTY_RE.findall(q)
    q_hours, q_nums = _quantities_in_hours(q), _numbers(q)
    amount = claim["amount"]
    if len(q_nums) > 1 or len(q_hours) > 1:
        probs.append(f"quote has more numbers than one claim can hold ({sorted(q_nums)} in {q!r})")
    if len(NUM_RE.findall(q)) > len(qty):
        probs.append(f"quote has a number with no time unit ({q!r}), which no claim field holds")
    if len(TIME_WORD_RE.findall(q)) > len(qty):
        probs.append(f"quote has a time word with no number ({q!r}), which the claim can't hold")
    if qty:
        if unit is None or amount * unit not in q_hours:          # compared in hours: '24 days' is not 24 hours
            probs.append(f"quote says {sorted(q_nums)} ({q!r}) but the claim says {amount} {claim['unit']}")
    elif amount != 0:
        probs.append(f"claim says {amount} {claim['unit']} but the quote has no number ({q!r})")
    # timing word
    said = {rel for rel, pat in RELATION_WORDS.items() if re.search(pat, q, re.I)}
    if said and claim["relation"] not in said:
        probs.append(f"quote says '{'/'.join(sorted(said))}' ({q!r}) but the claim says '{claim['relation']}'")
    elif not said:
        probs.append(f"quote has no timing word ({q!r}), so the claim's '{claim['relation']}' can't be checked")
    # other conditions, money, more than one promise (D14 #2)
    extra = [m.group(0) for m in FLAG_RE["condition"].finditer(q) if not HELD_CONDITIONS.fullmatch(m.group(0))]
    if extra:
        probs.append(f"quote has a condition the claim can't hold ({', '.join(dict.fromkeys(extra))}): {q!r}")
    money = [m.group(0) for m in MONEY_RE.finditer(q)]
    if money:
        probs.append(f"quote mentions money ({', '.join(dict.fromkeys(money))}), which no claim field holds: {q!r}")
    promises = [m.group(0) for m in PROMISE_RE.finditer(q)]
    promise_words = [m.group(0) for m in FLAG_RE["promise"].finditer(q)]
    commitments = [m.group(0) for m in FLAG_RE["commitment"].finditer(q)]
    if len(promise_words) > 1 or len(commitments) > 1:
        probs.append(f"quote has more than one promise ({', '.join(promises)}), more than one claim can hold: {q!r}")
    # anchor (D3.3, D14 #2)
    want = ANCHOR_CLASS.get(str(claim.get("anchor", "")).lower())
    found = _classes(q, ANCHOR_WORDS)
    if want is None:
        probs.append(f"claim anchor '{claim.get('anchor')}' is not one the scanner knows")
    elif len(found) > 1:
        probs.append(f"quote names more than one anchor ({', '.join(sorted(found))}): {q!r}")
    elif found and want not in found:
        probs.append(f"quote's anchor is '{next(iter(found))}' ({q!r}) but the claim says '{claim['anchor']}'")
    elif not found:
        probs.append(f"quote names no anchor ({q!r}), so the claim's '{claim['anchor']}' can't be checked")
    # topic (D14 #2)
    topics = _classes(q, TOPIC_WORDS)
    if claim.get("topic") not in TOPIC_WORDS:
        probs.append(f"claim topic '{claim.get('topic')}' has no words the scanner knows")
    elif claim["topic"] not in topics:
        probs.append(f"quote is about {sorted(topics) or 'no known topic'} ({q!r}) but the claim's topic is "
                     f"'{claim['topic']}'")
    elif len(topics) > 1:
        probs.append(f"quote names more than one topic ({', '.join(sorted(topics))}): {q!r}")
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
    # step 2 (on the straightened text; same positions as the raw draft)
    uncovered = {}
    scan = normalize(draft)
    for cat, rx in FLAG_RE.items():
        for m in rx.finditer(scan):
            r.flagged.append((cat, m.group(0), m.start()))
            if not any(a <= m.start() and m.end() <= b for a, b in r.spans):
                for n, (a, b) in enumerate(_sentences(scan), start=1):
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
