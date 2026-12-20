"""Parse free-text opening hours (Wikivoyage style, and simple OSM opening_hours) for one date.

Returns {"status": "open", "open": "HH:MM", "close": "HH:MM"} | {"status": "closed"} |
{"status": "unknown"}. Anything not understood is "unknown": never a guess.
"""
import re
from datetime import date

DAYS = ["mo", "tu", "we", "th", "fr", "sa", "su"]
ALIASES = {"m": "mo", "mon": "mo", "monday": "mo", "mondays": "mo", "mo": "mo",
           "tu": "tu", "tue": "tu", "tues": "tu", "tuesday": "tu", "tuesdays": "tu",
           "w": "we", "we": "we", "wed": "we", "wednesday": "we", "wednesdays": "we",
           "th": "th", "thu": "th", "thur": "th", "thurs": "th", "thursday": "th", "thursdays": "th",
           "f": "fr", "fr": "fr", "fri": "fr", "friday": "fr", "fridays": "fr",
           "sa": "sa", "sat": "sa", "saturday": "sa", "saturdays": "sa",
           "su": "su", "sun": "su", "sunday": "su", "sundays": "su"}
DASH = r"\s*(?:-|–|—|to)\s*"
TIME = r"(noon|midnight|\d{1,2}(?::\d{2}|\.\d{2})?\s*(?:am|pm|a\.m\.|p\.m\.)?)"
RANGE = re.compile(TIME + DASH + TIME, re.I)
DAYTOK = r"(?:mon|tue|tues|wed|thu|thur|thurs|fri|sat|sun|mo|tu|we|th|fr|sa|su|m|w|f)[a-z]*\.?"
DAYRANGE = re.compile(rf"\b({DAYTOK}){DASH}({DAYTOK})\b", re.I)
DAYONE = re.compile(rf"\b({DAYTOK})\b", re.I)
MONTHS = ["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"]
MON = r"(jan|feb|mar|apr|may|jun|jul|aug|sep|sept|oct|nov|dec)[a-z]*\.?"
MONTH_RANGE = re.compile(MON + DASH + MON, re.I)


def _month_ok(seg, on):
    """None if the segment names no month range; else whether `on` falls inside it."""
    m = MONTH_RANGE.search(seg)
    if not m:
        return None
    a, b = MONTHS.index(m.group(1).lower()[:3]), MONTHS.index(m.group(2).lower()[:3])
    mo = on.month - 1
    return (a <= mo <= b) if a <= b else (mo >= a or mo <= b)


VAGUE = re.compile(r"vary|varies|seasonal|check|call|appointment|by reservation only|may[–-]|summer|winter|except", re.I)


def _t(tok, other_pm=None):
    tok = tok.lower().replace(".", ":").replace(" ", "").replace("a:m:", "am").replace("p:m:", "pm")
    if tok == "noon":
        return 12 * 60
    if tok == "midnight":
        return 24 * 60
    m = re.fullmatch(r"(\d{1,2})(?::(\d{2}))?(am|pm)?", tok)
    if not m:
        return None
    h, mi, ap = int(m.group(1)), int(m.group(2) or 0), m.group(3) or other_pm
    if h > 24 or mi > 59:
        return None
    if ap == "pm" and h < 12:
        h += 12
    if ap == "am" and h == 12:
        h = 0
    return h * 60 + mi


def _norm_day(tok):
    return ALIASES.get(tok.lower().rstrip(".").rstrip("s") if tok.lower().rstrip(".") not in ALIASES else tok.lower().rstrip("."))


def _days_in(text):
    """Set of day codes mentioned in text, or None if no day words (meaning: every day)."""
    t = text.lower()
    if re.search(r"daily|every day|7 days|all week|24/7", t):
        return set(DAYS)
    found = set()
    for a, b in DAYRANGE.findall(t):
        da, db = _norm_day(a), _norm_day(b)
        if da and db:
            i, j = DAYS.index(da), DAYS.index(db)
            found.update(DAYS[i:j + 1] if i <= j else DAYS[i:] + DAYS[:j + 1])
    rest = DAYRANGE.sub(" ", t)
    for tok in DAYONE.findall(rest):
        d = _norm_day(tok)
        if d:
            found.add(d)
    if re.search(r"weekdays", t):
        found.update(DAYS[:5])
    if re.search(r"weekends?", t):
        found.update(DAYS[5:])
    return found or None


def _fmt(m):
    m = min(m, 23 * 60 + 59)
    return f"{m // 60:02d}:{m % 60:02d}"


def parse_for_date(text, on: date):
    if not text or not text.strip():
        return {"status": "unknown", "reason": "no hours listed"}
    t = text.strip()
    if re.fullmatch(r"(?i)24/7|open 24 hours|24 hours( daily)?", t):
        return {"status": "open", "open": "00:00", "close": "23:59", "windows": [["00:00", "23:59"]]}
    if VAGUE.search(t) and not RANGE.search(t):
        return {"status": "unknown", "reason": "hours text is vague"}
    want = DAYS[on.weekday()]
    segments = [s for s in re.split(r"[;,]|\band\b(?=\s*(?:" + DAYTOK + r"))", t) if s.strip()]
    hits, any_day_words, carried = [], False, None
    seasonal = any(_month_ok(seg, on) is not None for seg in segments)
    for seg in reversed(segments):  # "Mon, Wed 10-5" -> days in earlier segment share the later range
        mok = _month_ok(seg, on)
        if mok is False:
            carried = None
            continue
        r = RANGE.search(MONTH_RANGE.sub(" ", seg))
        days = _days_in(seg)
        if days:
            any_day_words = True
        if r:
            carried = r
        elif days and carried:
            r = carried
        if not r:
            continue
        if days is None or want in days:
            a_raw, b_raw = r.group(1), r.group(2)
            b_ap = re.search(r"(am|pm)", b_raw, re.I)
            a = _t(a_raw)
            b = _t(b_raw)
            if a is not None and not re.search(r"am|pm|noon|midnight", a_raw, re.I) and b_ap and b is not None:
                a2 = _t(a_raw, b_ap.group(1).lower())  # "10-5PM": 10 shares PM only if that keeps open < close
                a = a2 if a2 is not None and a2 < b else a
            if a is None or b is None:
                continue
            no_marks = not re.search(r"am|pm|noon|midnight|:", a_raw + b_raw, re.I)
            if no_marks and a <= 12 * 60 and b <= 12 * 60:
                return {"status": "unknown", "reason": "ambiguous hours without AM or PM"}
            if b <= a:
                b = 24 * 60  # closes after midnight: cap at end of day
            hits.append((a, b, days is None))
    if not hits:
        if any_day_words and RANGE.search(t):
            return {"status": "closed", "reason": f"no hours listed for {want}"}
        return {"status": "unknown", "reason": "could not read hours"}
    specific = [h for h in hits if not h[2]] or hits
    windows = sorted({(h[0], h[1]) for h in specific})
    out = {"status": "open", "open": _fmt(windows[0][0]), "close": _fmt(max(w[1] for w in windows)),
           "windows": [[_fmt(a), _fmt(b)] for a, b in windows]}
    if seasonal:
        out["caveat"] = "seasonal hours: this is the listed season for the date"
    elif VAGUE.search(t):
        out["caveat"] = "hours text has conditions; check before going"
    return out
