"""PLAN.md S7 and S10: the checks in EVIDENCE.md. Each reads the SOURCE (raw JSON, structured fields,
the posting's own sentences) with code, never with the model that produced the claim."""
from __future__ import annotations

import json
import re

from js3 import score as js3score

NEG = re.compile(r"\b(not|unable|aren't able|are not able|cannot|can't|do not|don't|does not|will not|won't|"
                 r"no)\b[^.]{0,60}\bsponsor|\bnot (?:eligible|able) for (?:visa )?sponsorship|no (?:visa )?sponsorship",
                 re.I)
POS = re.compile(r"\b(we do sponsor|will sponsor|can sponsor|we sponsor|offers? (?:visa )?sponsorship|"
                 r"sponsorship (?:is )?available)\b", re.I)
PAY = re.compile(r"\$\s?(\d{1,3}(?:,\d{3})+|\d+(?:\.\d+)?)\s?([kK])?\s?(?:-|–|—|to)\s?\$?\s?"
                 r"(\d{1,3}(?:,\d{3})+|\d+(?:\.\d+)?)\s?([kK])?")


def _num(s: str, k: str) -> int:
    v = float(s.replace(",", ""))
    return int(v * 1000) if k else int(v)


def sentences(text: str) -> list:
    return [s.strip() for s in re.split(r"(?<=[.!?])\s+|\n+", text or "") if s.strip()]


# ---- S10: an independent reader of the raw response (not providers.parse) -----------------------
def raw_ids(system: str, raw: bytes) -> list:
    jobs = json.loads(raw)["jobs"]
    if system == "ashby":
        jobs = [j for j in jobs if j.get("isListed") is not False]
    return [str(j["id"]) for j in jobs]


# ---- S7: one check per claim ---------------------------------------------------------------------
def sponsorship_in_text(text: str) -> str:
    """'yes' | 'no' | 'conflicting' | 'not stated', from the posting's own sentences (PLAN.md v2, R3)."""
    sents = [s for s in sentences(text) if re.search(r"sponsor", s, re.I)]
    neg = any(NEG.search(s) for s in sents)
    pos = any(POS.search(s) for s in sents)
    if neg and pos:
        return "conflicting"
    return "no" if neg else "yes" if pos else "not stated"


def check_sponsorship(claim: dict, text: str) -> dict:
    src = sponsorship_in_text(text)
    v = (claim or {}).get("value", "not stated")
    ok = (v == src) or (src == "conflicting" and v == "unclear")
    return {"check": "sponsorship sentence reader", "source_says": src,
            "status": "verified" if ok else ("unverified" if src == "not stated" else "contradicted")}


def pay_in_text(text: str):
    m = PAY.search(text or "")
    if not m:
        return None
    return (_num(m.group(1), m.group(2)), _num(m.group(3), m.group(4)))


def check_pay(claim: dict, text: str) -> dict:
    src = pay_in_text(text)
    v = (claim or {}).get("value")
    if src is None:
        status = "verified" if v in (None, "not stated") else "contradicted"
        return {"check": "pay regex over source text", "source_says": "not stated", "status": status}
    nums = [int(float(x.replace(",", ""))) for x in re.findall(r"\d[\d,]*(?:\.\d+)?", str(v or ""))]
    nums = [n * 1000 if n < 1000 else n for n in nums]
    ok = len(nums) >= 2 and abs(nums[0] - src[0]) <= 1 and abs(nums[1] - src[1]) <= 1
    return {"check": "pay regex over source text", "source_says": f"${src[0]:,}-${src[1]:,}",
            "status": "verified" if ok else "contradicted"}


def check_experience(claim: dict, posting: dict, flt: dict) -> dict:
    r = js3score.score(posting, flt)
    src = r.get("years_asked")
    v = (claim or {}).get("value")
    try:
        v = int(v)
    except (TypeError, ValueError):
        v = None
    ok = (src is None and v is None) or (src is not None and v == src)
    return {"check": "FILTER.md R17 years reader (code)", "source_says": src if src is not None else "not stated",
            "status": "verified" if ok else "contradicted"}


def check_location(claim: dict, posting: dict) -> dict:
    loc = (posting.get("location") or "").lower()
    v = ((claim or {}).get("value") or "").lower()
    field_remote = "remote" in loc
    field_boston = "boston" in loc
    if v == "remote":
        ok = field_remote
    elif v == "boston":
        ok = field_boston
    elif v == "other":
        ok = not field_remote and not field_boston
    else:
        ok = False
    return {"check": "structured location field", "source_says": posting.get("location") or "(empty)",
            "status": "verified" if ok else "contradicted"}


def check_quote(claim: dict, posting: dict) -> bool:
    q = re.sub(r"\s+", " ", (claim or {}).get("quote") or "").strip()
    if not q:
        return True
    hay = re.sub(r"\s+", " ", " ".join([posting.get("title") or "", posting.get("location") or "",
                                        posting.get("text") or ""]))
    return q in hay
