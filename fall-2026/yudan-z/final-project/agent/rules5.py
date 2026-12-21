"""Item rules v5 (FINAL-PLAN.md §2): the JS5 rules (filter v4, citizenship, location, escalation) plus
R-DEADLINE, R-DEGREE and R-MEMORY. No network, no model: every reason can be recomputed from the text."""
import datetime as dt
import re

from agent import checks as C
from agent import filter as F
from agent import gate as G

APPLY = re.compile(r"\b(apply|applying|applications?|deadline|accepting|submission|submit)\b", re.I)
MON = {m: i for i, ms in enumerate(["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"], 1)
       for m in [ms]}
DATE = (r"(?:(?P<mon>Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|June?|July?|Aug(?:ust)?|Sept?(?:ember)?|"
        r"Oct(?:ober)?|Nov(?:ember)?|Dec(?:ember)?)\.?\s+(?P<day>\d{1,2})(?:st|nd|rd|th)?,?\s+(?P<year>\d{4})"
        r"|(?P<m2>\d{1,2})/(?P<d2>\d{1,2})/(?P<y2>\d{4})"
        r"|(?P<y3>\d{4})-(?P<m3>\d{2})-(?P<d3>\d{2}))")
END = re.compile(r"\b(through|thru|until|till|by|before|deadline|closes?|closed|closing|ends?|no later than)\b"
                 r"[^.;]{0,40}?" + DATE, re.I)
CURRENT = re.compile(r"\b(currently\s+(pursuing|enrolled)|enrolled\s+in)\b", re.I)
BACHELOR = re.compile(r"\b(bachelor|undergraduate|B\.?A\.?|B\.?S\.?)\b", re.I)
GRAD = re.compile(r"\b(master|M\.S\.|MBA|graduate\s+(degree|student|program)|Ph\.?D)", re.I)


def sentences(text):
    return [s.strip() for s in re.split(r"(?<=[.!?])\s+", C.normalise(text)) if s.strip()]


def _date(m):
    try:
        if m.group("mon"):
            return dt.date(int(m.group("year")), MON[m.group("mon")[:3].lower()], int(m.group("day")))
        if m.group("m2"):
            return dt.date(int(m.group("y2")), int(m.group("m2")), int(m.group("d2")))
        return dt.date(int(m.group("y3")), int(m.group("m3")), int(m.group("d3")))
    except ValueError:
        return None


def deadline(text, run_date):
    """R-DEADLINE. None if no application end date is stated; else the LATEST stated end date and whether it is
    before run_date (the last day itself still counts as open)."""
    found = []
    for s in sentences(text):
        if not APPLY.search(s):
            continue
        for m in END.finditer(s):
            d = _date(m)
            if d:
                found.append((d, s))
    if not found:
        return None
    d, s = max(found)
    return {"closed": d < run_date, "date": d.isoformat(), "quote": s[:300]}


def bachelor_only(text):
    """R-DEGREE. The sentence asking for a CURRENT bachelor's/undergraduate student, unless the posting anywhere
    mentions a master's, graduate student/program/degree, MBA or PhD. None if the rule does not fire."""
    t = C.normalise(text)
    if GRAD.search(t):
        return None
    for s in sentences(t):
        if CURRENT.search(s) and BACHELOR.search(s):
            return s[:300]
    return None


def outcome(posting, run_date, rules="v5", rejected=None, cfg=None):
    """-> {"outcome": "skip" | "escalate" | "proposable", "reasons": [...], "scored": filter-v4 result}"""
    cfg = cfg or F.load(G.os.path.join(G.ROOT, "filter", "filter-v4.json"))
    p = {"key": posting.get("key", ""), "title": posting.get("title", ""), "location": posting.get("location") or "",
         "text": posting.get("text") or ""}
    scored = F.score(p, cfg)
    skip, esc = G.offline_rules(posting, scored)
    esc = [f"authorisation words: {e}" if "names '" in e else e for e in esc]
    if rules == "v5":
        dl = deadline(p["text"], run_date)
        if dl and dl["closed"]:
            skip.append(f"deadline passed: applications closed {dl['date']} (run date {run_date}): \"{dl['quote']}\"")
        q = bachelor_only(p["text"])
        if q:
            skip.append(f"degree: asks for a current bachelor's/undergraduate student; Mira is a master's student: \"{q}\"")
        key = posting.get("key")
        if rejected and key in rejected:
            r = rejected[key]
            skip.append(f"rejected by {r['by']} on {r['at'][:10]} (fingerprint {r['fingerprint'][:12]}, item {r['n']}): "
                        f"{r.get('note', '')}")
    elif rules != "v4":
        raise ValueError(f"unknown rules {rules}")
    kind = "skip" if skip else ("escalate" if esc else "proposable")
    return {"outcome": kind, "reasons": skip if skip else esc, "scored": scored}
