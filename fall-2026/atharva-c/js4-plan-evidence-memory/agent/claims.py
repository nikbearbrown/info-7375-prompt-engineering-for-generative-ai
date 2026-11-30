"""S7: the claims the agent makes, each with an evidence pointer.

This module is the GENERATOR. agent/verify.py is the CHECK and re-derives each
claim from the raw files (not from postings.jsonl, diff.json or this code).

Run-level claims (kind "count"): listed today per board and in total, new,
relisted, not_listed, unobserved, liveness live / gone / unknown.

Per shortlisted posting (worker A keeps it today):
    listed       "in today's board list"                       (S3 postings)
    live         live / gone / unknown / "not checked"         (S5 liveness row)
    new          true / false                                   (S4 diff)
    location     the location string                            (posting field)
    remote       true if the location says Remote               (posting field)
    sponsorship  what the posting says, with a verbatim quote   (posting text)
    pay          first $ range in the text, with the quote      (posting text)
"""

from __future__ import annotations

import re

PAY = re.compile(
    r"\$\s?(\d{1,3}(?:,\d{3})+|\d+(?:\.\d+)?)\s?([kK])?(?:\s*(?:USD|usd))?\s*(?:-|–|—|to)\s*"
    r"\$?\s?(\d{1,3}(?:,\d{3})+|\d+(?:\.\d+)?)\s?([kK])?")
SPONSOR = re.compile(r"sponsor|visa|work authori[sz]ation|authori[sz]ed to work", re.I)
NEG = re.compile(r"\b(not|unable|no|cannot|can't|won't|will not|does not|do not)\b", re.I)


def _num(s: str, k: str | None) -> int:
    v = float(s.replace(",", ""))
    return int(round(v * 1000 if k else v))


def extract_pay(text: str):
    m = PAY.search(text or "")
    if not m:
        return None
    return {"min": _num(m.group(1), m.group(2)), "max": _num(m.group(3), m.group(4)), "quote": m.group(0)}


def _sentence(text: str, start: int, end: int) -> str:
    cut = [text.rfind(c, 0, start) for c in (".", "\n", "!", "?")]
    s = max(cut) + 1
    ends = [i for i in (text.find(c, end) for c in (".", "\n", "!", "?")) if i >= 0]
    e = min(ends) + 1 if ends else len(text)
    return text[s:e].strip()


def extract_sponsorship(text: str) -> dict:
    m = SPONSOR.search(text or "")
    if not m:
        return {"value": "not stated", "quote": None}
    q = _sentence(text, m.start(), m.end())
    low = q.lower()
    if "sponsor" in low or "visa" in low:
        value = "says it will not sponsor" if NEG.search(q) else "mentions sponsorship"
    else:
        value = "asks for existing work authorization"
    return {"value": value, "quote": q}


def build(run_id: str, postings: list[dict], diff: dict, liveness: list[dict], notes: dict,
          report: dict, liveness_skipped: bool) -> list[dict]:
    claims = []
    rd = f"out/{run_id}"

    def count(name, value, file, path):
        claims.append({"id": f"count:{name}", "kind": "count", "name": name, "value": value,
                       "evidence": {"file": file, "path": path}})

    for b in report["boards"]:
        if b["status"] == "ok":
            count(f"listed:{b['board']}", b["jobs"], f"{rd}/report.json", f"boards[{b['board']}].jobs")
    count("listed:total", sum(b.get("jobs", 0) for b in report["boards"] if b["status"] == "ok"),
          f"{rd}/report.json", "boards[*].jobs")
    for k in ("new", "relisted", "not_listed", "unobserved"):
        count(k, len(diff[k]), f"{rd}/diff.json", k)
    for k in ("live", "gone", "unknown"):
        count(f"liveness:{k}", sum(1 for r in liveness if r["result"] == k), f"{rd}/liveness.jsonl", f"result=={k}")

    by_uid = {p["uid"]: p for p in postings}
    live_by = {r["uid"]: r for r in liveness}
    new = set(diff["new"])
    for uid in sorted(u for u, ws in notes.items() if ws.get("A", {}).get("keep") and ws["A"]["run_id"] == run_id):
        p = by_uid.get(uid)
        if p is None:
            continue
        ev = {"file": f"{rd}/postings.jsonl", "path": f"uid={uid}"}
        claims.append({"id": f"{uid}:listed", "kind": "listed", "uid": uid, "value": True, "evidence": ev})
        lr = live_by.get(uid)
        lv = lr["result"] if lr else "not checked"
        claims.append({"id": f"{uid}:live", "kind": "live", "uid": uid, "value": lv,
                       "evidence": {"file": f"{rd}/liveness.jsonl", "path": f"uid={uid}"}})
        claims.append({"id": f"{uid}:new", "kind": "new", "uid": uid, "value": uid in new,
                       "evidence": {"file": f"{rd}/diff.json", "path": "new"}})
        claims.append({"id": f"{uid}:location", "kind": "location", "uid": uid, "value": p["location"], "evidence": ev})
        claims.append({"id": f"{uid}:remote", "kind": "remote", "uid": uid,
                       "value": "remote" in (p["location"] or "").lower(), "evidence": ev})
        s = extract_sponsorship(p["text"])
        claims.append({"id": f"{uid}:sponsorship", "kind": "sponsorship", "uid": uid, "value": s["value"],
                       "quote": s["quote"], "evidence": ev})
        pay = extract_pay(p["text"])
        claims.append({"id": f"{uid}:pay", "kind": "pay", "uid": uid,
                       "value": None if pay is None else {"min": pay["min"], "max": pay["max"]},
                       "quote": None if pay is None else pay["quote"], "evidence": ev})
    return claims
