"""Python readings of a posting used by the per-posting rules. No Claude call, no network.
sponsorship() is copied unchanged from js4-plan-evidence-memory/src/js4/readings.py (rules: config/claim-rules.json);
greenhouse_location_type()/remote_structured() are reduced copies of the JS4 functions of the same purpose."""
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


def work_authorization(text: str | None, patterns: list[str]) -> list[dict]:
    t = norm(text)
    out = []
    for pat in patterns:
        m = re.search(pat, t)
        if m:
            lo = max(0, m.start() - 60)
            out.append({"pattern": pat, "at": m.start(), "context": t[lo:m.end() + 60]})
    return out


def greenhouse_location_type(raw_job: dict) -> str | None:
    for m in raw_job.get("metadata") or []:
        if isinstance(m, dict) and str(m.get("name", "")).casefold() == "location type":
            v = m.get("value")
            return v if isinstance(v, str) else (", ".join(v) if isinstance(v, list) else None)
    return None


def remote_structured(ats: str, raw_job: dict) -> str:
    """remote | hybrid | onsite | none | conflicting, from the board's structured fields only."""
    if ats == "greenhouse":
        lt = (greenhouse_location_type(raw_job) or "").strip().casefold()
        return {"remote": "remote", "hybrid": "hybrid", "on-site": "onsite", "onsite": "onsite", "in-office": "onsite"}.get(lt, "none")
    wt, ir = (raw_job.get("workplaceType") or "").casefold(), raw_job.get("isRemote")
    wv = {"remote": "remote", "hybrid": "hybrid", "onsite": "onsite"}.get(wt)
    if wv is None:
        return "remote" if ir else "none"
    if (ir is True and wv != "remote") or (ir is False and wv == "remote"):
        return "conflicting"
    return wv
