"""S7's independent readings of a posting: Python lookups against the posting itself (PLAN.md §3).

None of these calls Claude, and none reads Claude's output. Each takes the posting (text + the
structured fields exactly as the board sent them) and returns what the source says, or that it
says nothing, or that it says two things.
"""
from __future__ import annotations

import re

from .textnorm import norm

SPONSOR_VALUES = ("sponsors", "case-by-case", "does-not-sponsor")


def sponsorship(text: str | None, rules: dict) -> dict:
    """-> {value: one of SPONSOR_VALUES | 'none' | 'mixed', matches: [{value, pattern, at, span}]}"""
    t = norm(text)
    matches = []
    for value in SPONSOR_VALUES:
        for pat in rules["sponsorship"][value]:
            for m in re.finditer(pat, t):
                matches.append({"value": value, "pattern": pat, "at": m.start(), "span": t[m.start():m.end()]})
    found = {m["value"] for m in matches}
    if not found:
        value = "none"
    elif "does-not-sponsor" in found and found - {"does-not-sponsor"}:
        value = "mixed"
    elif "case-by-case" in found:
        value = "case-by-case"
    else:
        value = found.pop()
    return {"value": value, "matches": matches}


MONEY = re.compile(r"(?<![\w$])(?P<cur>\$|usd ?|£|€|cad ?\$?|c\$)\s?(?P<num>\d{1,3}(?:,\d{3})+|\d{1,3}(?:\.\d{3})+(?![\d,])|\d+(?:\.\d+)?)\s?(?P<k>k\b)?", re.I)
# v0.3 (PLAN §10 change 1): the currency AFTER the number ("4,615 USD", day-1 Anthropic Fellows)
MONEY_SUFFIX = re.compile(r"(?<![\w$£€.,])(?P<num>\d{1,3}(?:,\d{3})+|\d{1,3}(?:\.\d{3})+(?![\d,])|\d+)\s?(?P<cur>usd|eur|gbp|cad)\b", re.I)


def _number(num: str, cur: str) -> float:
    """'190,000' -> 190000. v0.3: '110.896' after a euro sign (or before EUR) is European thousands, not 110.9."""
    if re.fullmatch(r"\d{1,3}(?:\.\d{3})+", num) and cur.upper() in ("€", "EUR"):
        return float(num.replace(".", ""))
    return float(num.replace(",", ""))


def money_amounts(text: str | None) -> list[dict]:
    """Every money amount in the text: {amount, currency, at}. '$190,000', '$190k', '£85,000', '€110.896', '4,615 USD'."""
    out, seen = [], set()
    t = norm(text)
    for m in MONEY.finditer(t):
        cur = m.group("cur").strip().rstrip("$").strip() or "$"
        cur = {"$": "USD", "usd": "USD"}.get(cur, cur.upper())
        tail = t[m.end():m.end() + 5].strip().upper()
        n = _number(m.group("num"), "EUR" if tail.startswith("EUR") else cur)
        if m.group("k"):
            n *= 1000
        out.append({"amount": int(n) if n == int(n) else n, "currency": cur, "at": m.start()})
        seen.add(m.start("num"))
    for m in MONEY_SUFFIX.finditer(t):
        if m.start("num") in seen:
            continue
        n = _number(m.group("num"), m.group("cur"))
        out.append({"amount": int(n) if n == int(n) else n, "currency": m.group("cur").upper(), "at": m.start()})
    return sorted(out, key=lambda a: a["at"])


def greenhouse_location_type(raw_job: dict) -> str | None:
    for m in raw_job.get("metadata") or []:
        if isinstance(m, dict) and str(m.get("name", "")).casefold() == "location type":
            v = m.get("value")
            return v if isinstance(v, str) else (", ".join(v) if isinstance(v, list) else None)
    return None


def structured_places(ats: str, raw_job: dict) -> list[str]:
    """The employer's own location fields, not the parser's joined string (review C10)."""
    if ats == "greenhouse":
        out = [p.strip() for p in re.split(r"[|;]", ((raw_job.get("location") or {}).get("name") or "")) if p.strip()]
        for o in raw_job.get("offices") or []:
            if isinstance(o, dict):
                out += [x for x in (o.get("name"), o.get("location")) if x]
        return out
    out = [raw_job.get("location") or ""] + [s.get("location", "") for s in raw_job.get("secondaryLocations") or [] if isinstance(s, dict)]
    pa = ((raw_job.get("address") or {}).get("postalAddress") or {})
    if pa:
        out.append(", ".join(x for x in (pa.get("addressLocality"), pa.get("addressRegion"), pa.get("addressCountry")) if x))
    return [x for x in out if x]


def remote_reading(ats: str, raw_job: dict) -> dict:
    """-> {value: remote | hybrid | onsite | none | conflicting, fields: {...}} from structured fields only."""
    if ats == "greenhouse":
        lt = greenhouse_location_type(raw_job)
        fields = {"metadata.Location Type": lt}
        v = {"remote": "remote", "hybrid": "hybrid", "on-site": "onsite", "onsite": "onsite", "in-office": "onsite"}.get((lt or "").strip().casefold())
        return {"value": v or "none", "fields": fields}
    wt, ir = raw_job.get("workplaceType"), raw_job.get("isRemote")
    fields = {"workplaceType": wt, "isRemote": ir}
    wv = {"remote": "remote", "hybrid": "hybrid", "onsite": "onsite"}.get((wt or "").casefold())
    if wv is None and ir is None:
        return {"value": "none", "fields": fields}
    if wv is None:
        return {"value": "remote" if ir else "none", "fields": fields}
    if ir is True and wv != "remote":
        return {"value": "conflicting", "fields": fields}
    if ir is False and wv == "remote":
        return {"value": "conflicting", "fields": fields}
    return {"value": wv, "fields": fields}
