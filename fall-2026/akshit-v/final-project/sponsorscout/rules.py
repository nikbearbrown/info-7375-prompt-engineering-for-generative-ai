"""CONTRACT §3.1 and §4: the posting rules. Code decides; the LLM only gives a second opinion (§7).

Each rule returns its decision AND the words it rested on, so the evidence card can show the quote.
"""
import ast
import re

# ── title rule (G3, G4; TC-19..21) ──────────────────────────────────────────
SENIORITY = re.compile(r"\b(senior|sr\.?|staff|lead|principal|manager|director)\b", re.I)   # "Sr." = Senior
DATA_WORD = re.compile(r"\bdata\b", re.I)       # TC-21: "Data" as a whole word. CONTRACT §3.1 says "contains": open question for me (2026-12-19)
ROLE_WORD = re.compile(r"engineer|analyst|scientist", re.I)
BI_TITLE = re.compile(r"\bbusiness\s+intelligence\s+engineer|\bbusiness\s+analyst", re.I)


def title_rule(title: str) -> dict:
    t = title or ""
    m = SENIORITY.search(t)
    if m:
        return {"ok": False, "why": f"seniority word {m.group(0)!r}"}
    if (DATA_WORD.search(t) and ROLE_WORD.search(t)) or BI_TITLE.search(t):
        return {"ok": True, "why": "title rule"}
    return {"ok": False, "why": "no title match"}


def sponsored_titles(value) -> list:
    """The 80 Days `top_job_titles_sponsored` cell: a Python-list string "['A', 'B']" or "A; B"."""
    if isinstance(value, list):
        return [str(x) for x in value]
    s = (value or "").strip()
    if not s:
        return []
    if s.startswith("["):
        try:
            v = ast.literal_eval(s)
            if isinstance(v, (list, tuple)):
                return [str(x) for x in v]
        except (ValueError, SyntaxError):
            pass
    return [x.strip() for x in s.split(";") if x.strip()]


def h_entry(value):
    """H (G8): the first sponsored title that passes the title rule, or None."""
    return next((t for t in sponsored_titles(value) if title_rule(t)["ok"]), None)


# ── years rule (G3; TC-22..24) ──────────────────────────────────────────────
WORDNUM = {"zero": 0, "one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8,
           "nine": 9, "ten": 10}
_N = r"(\d{1,2}|" + "|".join(WORDNUM) + r")"
# A number (or range), an optional "+" / "-plus" / "or more", then year(s) or yrs, with or without a space
# ("5 years", "5yrs", "5-plus years": TC-63). "4-year program" is never read: after "4" comes "-year", which is
# neither a range, a "plus" nor a year word (TC-24).
_PLUS = r"(\+|\s*-?\s*plus\b|\s+or\s+more)?"
YEARS = re.compile(r"(?<![\w.-])" + _N + r"(?:\s*(?:-|–|—|to)\s*" + _N + r")?" + _PLUS + r"\s*(?:years?|yrs?)\b",
                   re.I)
# "a year of experience" (TC-63): only with "of" after it, so "twice a year" is never read.
A_YEAR = re.compile(r"(?<![\w.-])(an?)\s+(?:years?|yrs?)(?=\s+of\b)", re.I)
# "a decade of experience" (TC-63): ten years per decade.
DECADE = re.compile(r"(?<![\w.-])(an?|one|two|three|\d)\s+decades?\b", re.I)
NOT_EXPERIENCE = re.compile(r"\b(vest\w*|within|every|after|past|last|founded|since|ago|old|warranty|tenure|"
                            r"history|anniversary|program|degree)\b", re.I)


def _num(s):
    s = s.lower()
    if s in ("a", "an"):
        return 1
    return WORDNUM[s] if s in WORDNUM else int(s)


def _year_mentions(text):
    """(years, exact words, start, end) for every way a number of years is written."""
    for m in YEARS.finditer(text):
        yield _num(m.group(1)), m.group(0), m.start(), m.end()
    for m in A_YEAR.finditer(text):
        yield 1, m.group(0), m.start(), m.end()
    for m in DECADE.finditer(text):
        yield 10 * _num(m.group(1)), m.group(0), m.start(), m.end()


def years_rule(text: str) -> dict:
    """ok if no years are stated, or every stated minimum is 2 or fewer (TC-23: any minimum above 2 fails)."""
    text = text or ""
    found = []
    for n, words, start, end in _year_mentions(text):
        before = text[max(0, start - 25):start]
        after = text[end:end + 15]
        if NOT_EXPERIENCE.search(before) or re.match(r"\s*(old|ago|program|degree)\b", after, re.I):
            continue
        found.append((n, words.strip()))
    if not found:
        return {"ok": True, "min_years": None, "quote": None, "why": "no years stated"}
    worst = max(found, key=lambda x: x[0])
    ok = worst[0] <= 2
    return {"ok": ok, "min_years": worst[0], "quote": worst[1],
            "why": "minimum of 2 years or fewer" if ok else f"asks for a minimum of {worst[0]} years"}


# ── location rule (§4; TC-25..27) ───────────────────────────────────────────
LOC_SPLIT = re.compile(r"\s*(?:,|;|/|\||\(|\)|\s[-–]\s)\s*")


def location_rule(location: str, excluded: list) -> dict:
    """A list entry must EQUAL a part of the location (case ignored); a substring is not enough (TC-26)."""
    parts = [p.strip().lower() for p in LOC_SPLIT.split(location or "") if p.strip()]
    ex = {e.strip().lower() for e in excluded or []}
    hit = next((p for p in parts if p in ex), None)
    return {"ok": hit is None, "location": location or "", "hit": hit,
            "why": f"excluded location {hit!r}" if hit else "location allowed"}


# ── sponsorship / citizenship exclusion (G6: JS5 rule, extended for a bare "we do not sponsor") ─────
WINDOW = 80
SPONSOR_WORD = re.compile(r"\bsponsor(s|ed|ing|ship)?\b|\bauthori[sz]ed to work\b|\bwork authori[sz]ation\b|"
                          r"\bright to work\b", re.I)
IMMIGRATION = re.compile(r"\b(visas?|immigration|H-?1B|green card|work authori[sz]ation|authori[sz]ed to work|"
                         r"right to work|employment[- ]based|OPT|CPT)\b", re.I)
NEGATION = re.compile(r"\b(not|unable|cannot|can't|won't|no|without|never)\b", re.I)
# Found by my TC-33/TC-07/TC-11: "We do not sponsor." has no immigration word, so JS5's window rule missed it.
BARE_DENIAL = re.compile(r"\b(?:(?:do|does|will|can|are|is)\s+not|don't|doesn't|won't|cannot|can't|unable\s+to|"
                         r"not\s+able\s+to)\s+(?:currently\s+|presently\s+)?(?:offer\s+|provide\s+)?sponsor\w*"
                         r"|\bno\s+(?:visa\s+)?sponsorship\b|\bsponsorship\s+(?:is\s+)?not\s+(?:available|offered|provided)\b",
                         re.I)
CITIZEN_REQ = re.compile(
    r"\b(must|required to|requires?|need to|needs to|have to)\b[^.;]{0,60}\b(US citizen(ship)?|citizenship|"
    r"security clearance|clearance)\b"
    r"|\b(US citizenship|citizenship|security clearance|active clearance)\s+(?:is\s+|are\s+)?(required|mandatory)\b",
    re.I)
SENTENCE_END = re.compile(r"(?<=[.!?])\s+|\n+")


def us_norm(text: str) -> str:
    """'U.S.' / 'U.S.A.' -> 'US' so a sentence is not cut at "U.S. " (JS5, 2026-12-13)."""
    return re.sub(r"\bU\.S\.(A\.)?", "US", text or "")


def exclusion_rule(text: str) -> dict:
    t = us_norm(text)
    for s in SENTENCE_END.split(t):
        if CITIZEN_REQ.search(s):
            return {"excluded": True, "kind": "citizenship required", "quote": s.strip()[:240]}
    m = BARE_DENIAL.search(t)
    if m:
        s = next((x for x in SENTENCE_END.split(t) if m.group(0) in x), m.group(0))
        return {"excluded": True, "kind": "does not sponsor", "quote": s.strip()[:240]}
    for m in SPONSOR_WORD.finditer(t):
        w = t[max(0, m.start() - WINDOW):m.end() + WINDOW]
        if IMMIGRATION.search(w) and re.search(r"sponsor", w, re.I) and NEGATION.search(w):
            return {"excluded": True, "kind": "does not sponsor", "quote": w.strip()}
    return {"excluded": False, "kind": None, "quote": None}


# ── one posting ─────────────────────────────────────────────────────────────
def evaluate_posting(p: dict, excluded_locations: list) -> dict:
    """All the rules for one posting. `qualifies` is the code's decision; `would_qualify_but_excluded` feeds rule 3."""
    title = title_rule(p.get("title"))
    years = years_rule(p.get("text"))
    loc = location_rule(p.get("location"), excluded_locations)
    excl = exclusion_rule(p.get("text"))
    other_ok = title["ok"] and years["ok"] and loc["ok"]
    return {"id": p.get("id"), "title": p.get("title"), "location": p.get("location"), "url": p.get("url"),
            "title_rule": title, "years_rule": years, "location_rule": loc, "exclusion_rule": excl,
            "passes_title_seniority": title["ok"],
            "qualifies": other_ok and not excl["excluded"],
            "would_qualify_but_excluded": other_ok and excl["excluded"]}
