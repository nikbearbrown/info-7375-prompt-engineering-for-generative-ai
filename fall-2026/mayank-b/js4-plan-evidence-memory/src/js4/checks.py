"""S7: check each Claude claim against the posting itself. Python only; never calls or re-asks Claude.

Verdicts: supported | contradicted | not-found | conflicting-source | unverifiable (| call-failed from S6).
Only `supported` claims become facts in memory (PLAN §3, edge S7 -> S8).

Why these fail differently from the generator (EVIDENCE-MATRIX.md): Claude reads meaning and can be
persuaded, can paraphrase a quote, or can misread a hedge. These checks read exact strings and the board's
structured fields; they cannot be persuaded and cannot paraphrase, but they also cannot understand a
sentence they have no rule for. When they have no rule, they say `unverifiable`, not `supported`.
"""
from __future__ import annotations

import re

from . import readings
from .textnorm import find_quote, norm

PAY_WORDS = re.compile(r"salary|compensation|pay|base|range|ote|wage|per hour|annual", re.I)


def _quote_check(claim: dict, text: str) -> dict:
    q = claim.get("quote") or ""
    at = find_quote(text, q)
    return {"quote": q[:300], "quote_found_at": at}


def check_sponsorship(claim: dict, text: str, rules: dict) -> dict:
    v = claim.get("value")
    reading = readings.sponsorship(text, rules)
    ev = {"claimed": v, "rules_reading": reading["value"], "rule_matches": reading["matches"][:5], **_quote_check(claim, text)}
    if v == "not stated":
        verdict = "supported" if reading["value"] == "none" else "contradicted"
    elif ev["quote_found_at"] < 0:
        verdict = "not-found"
    elif reading["value"] in ("none", "mixed"):
        verdict = "unverifiable"
    else:
        verdict = "supported" if reading["value"] == v else "contradicted"
    return {"field": "sponsorship", "verdict": verdict, "evidence": ev}


def check_pay(claim: dict, text: str, structured: dict | None = None) -> dict:
    amounts = readings.money_amounts(text)
    near_pay = [a for a in amounts if PAY_WORDS.search(norm(text)[max(0, a["at"] - 160):a["at"] + 40])]
    lo, hi = claim.get("min"), claim.get("max")
    ev = {"claimed": {"min": lo, "max": hi, "currency": claim.get("currency"), "period": claim.get("period")},
          "amounts_in_text": sorted({a["amount"] for a in amounts})[:20],
          "amounts_near_pay_words": sorted({a["amount"] for a in near_pay})[:20],
          "structured": structured, **_quote_check(claim, text)}
    if lo is None and hi is None:
        verdict = "supported" if not near_pay else "contradicted"
    else:
        in_text = {a["amount"] for a in amounts}
        nums_ok = all(x is None or x in in_text for x in (lo, hi))
        if structured and structured.get("min") is not None:
            struct_ok = (lo, hi) == (structured["min"], structured["max"])
            verdict = "supported" if nums_ok and struct_ok else "contradicted"
            ev["structured_agrees"] = struct_ok
        elif ev["quote_found_at"] < 0 and not nums_ok:
            verdict = "not-found"
        else:
            verdict = "supported" if nums_ok else "contradicted"
    return {"field": "pay", "verdict": verdict, "evidence": ev}


def _parts(s: str) -> list[str]:
    return [p.strip() for p in re.split(r"\s*(?:\||;|/| or | and |\n)\s*", s or "") if p.strip()]


def _city(s: str) -> str:
    return norm(s).split(",")[0].strip()


def check_location(claim: dict, ats: str, raw_job: dict, text: str) -> dict:
    v = (claim.get("value") or "").strip()
    places = readings.structured_places(ats, raw_job)
    ev = {"claimed": v, "structured_places": places[:12], **_quote_check(claim, text)}
    if norm(v) in ("not stated", ""):
        verdict = "supported" if not places else "contradicted"
        return {"field": "location", "verdict": verdict, "evidence": ev}
    cities = {_city(p) for p in places} | {norm(p) for p in places}
    parts = _parts(v)
    unmatched = [p for p in parts if _city(p) not in cities and not any(_city(p) and _city(p) in c for c in cities)
                 and norm(p) not in ("remote", "remote, us", "remote - us", "united states")]
    ev["unmatched_parts"] = unmatched
    if not places:
        verdict = "unverifiable"
    else:
        verdict = "supported" if not unmatched else "contradicted"
    return {"field": "location", "verdict": verdict, "evidence": ev}


def check_remote(claim: dict, ats: str, raw_job: dict, text: str) -> dict:
    v = claim.get("value")
    r = readings.remote_reading(ats, raw_job)
    ev = {"claimed": v, "structured": r, **_quote_check(claim, text)}
    if r["value"] == "conflicting":
        verdict = "conflicting-source"
    elif r["value"] == "none":
        verdict = "unverifiable" if v != "not stated" else "supported"
    elif v == "not stated":
        verdict = "contradicted"
    else:
        verdict = "supported" if r["value"] == v else "contradicted"
    return {"field": "remote", "verdict": verdict, "evidence": ev}


def check_all(claims: dict, posting: dict, raw_job: dict, rules: dict, pay_structured: dict | None = None) -> list[dict]:
    text = posting.get("text") or ""
    return [check_location(claims["location"], posting["ats"], raw_job, text),
            check_remote(claims["remote"], posting["ats"], raw_job, text),
            check_sponsorship(claims["sponsorship"], text, rules),
            check_pay(claims["pay"], text, pay_structured)]
