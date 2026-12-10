"""JS5: the approval gate (APPROVAL.md). A shortlist is a proposal; the gate releases it only to an exact, in-time, owner-given yes.

- The fingerprint is the sha256 of the proposal's canonical JSON (sorted keys, no whitespace), without "created_at".
- decide() answers release, refuse ("no"), or defer ("not yet"), and marks held-back postings "escalate" ("needs someone else").
- The predicate (APPROVAL.md section 3): an approval for this exact fingerprint; given by the owner through the interactive command;
  approved within 48 h of the snapshot and less than 48 h old; the same scope; every reviewed posting live at release (an
  independent lookup); not revoked and not superseded.
- Nothing in this module writes an approval. Approvals are entered only by scripts/js5_approve.py in an interactive terminal.
"""
import copy
import hashlib
import json
import re
from datetime import datetime, timedelta

from . import filter as flt

OWNER = "Ethan Gomes"
BUDGET = 10
APPROVE_WINDOW = timedelta(hours=48)
VALID_FOR = timedelta(hours=48)

# A clear refusal for a candidate who needs sponsorship: skip (APPROVAL.md sections 4-5)
MISMATCH = re.compile(
    r"\b(unable to|cannot|can't|will not|won't|do not|does not|not able to|not in a position to)\s+(provide\s+|offer\s+)?"
    r"(visa\s+|immigration\s+)?sponsor|\bno\s+(visa\s+|immigration\s+)?sponsorship\b|"
    r"\bwithout\s+(the\s+need\s+for\s+)?(current\s+or\s+future\s+)?(visa\s+|employment\s+)?sponsorship\b|"
    r"\b(security|government)\s+clearance\b|\bU\.?\s?S\.?\s+citizens?(hip)?\b|\bcitizenship\s+(is\s+)?required\b|"
    r"\bgreen\s+card\s+holders?\b", re.I)
# An ambiguous line nobody here can settle: escalate
ESCALATE = re.compile(r"\b(legal\s+)?right\s+to\s+work\b|\bauthori[sz]ed\s+to\s+work\b|\bwork\s+authori[sz]ation\b|"
                      r"\beligib(le|ility)\s+to\s+work\b|\bclearance\s+preferred\b|\bpreferred\b.*\bclearance\b", re.I)
ASK = "Ask the employer's recruiter whether they sponsor, or an immigration advisor"


_ABBR = re.compile(r"\b(U\.S\.A?\.?|e\.g\.|i\.e\.)")
_HOLD = "\u2024"   # a one-dot leader stands in for "." inside abbreviations while splitting, then is put back


def _sentences(text):
    """Sentences, without splitting at "U.S." or "e.g."; each sentence is returned word for word."""
    held = _ABBR.sub(lambda m: m.group(0).replace(".", _HOLD), text)
    return [s.replace(_HOLD, ".") for s in flt.sentences(held)]


def auth_verdict(text):
    """('clear' | 'mismatch' | 'escalate', the deciding sentence). A sponsorship offer (FILTER V1) settles it."""
    if not text:
        return "clear", ""
    v, span = flt.visa(text)
    if v == "offered":
        return "clear", span
    sents = _sentences(text)
    for s in sents:
        if MISMATCH.search(s) and not re.search(r"\bpreferred\b", s, re.I):
            return "mismatch", s
    for s in sents:
        if ESCALATE.search(s):
            return "escalate", s
    return "clear", ""


def canonical(p):
    q = {k: v for k, v in p.items() if k != "created_at"}
    return json.dumps(q, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()


def fingerprint(p):
    return hashlib.sha256(canonical(p)).hexdigest()


def build_proposal(items, scope, created_at, budget=BUDGET):
    """items: dicts with key, title, location, url, bucket, score, auth_text, and optionally liveness / facts.
    Dead postings and clear authorization refusals are skipped; ambiguous ones are escalated; 'cannot tell' is deferred."""
    shortlist, skipped, escalated, deferred = [], [], [], []
    for it in items:
        it = copy.deepcopy(it)
        text = it.pop("auth_text", "")
        base = {k: it[k] for k in ("key", "title", "location", "url", "score")}
        if it.get("liveness") == "gone":
            skipped.append(dict(base, reason="dead: the liveness lookup answered 404"))
            continue
        verdict, quote = auth_verdict(text)
        if verdict == "mismatch":
            skipped.append(dict(base, reason="authorization mismatch (Evan needs sponsorship)", quote=quote))
            continue
        if verdict == "escalate":
            escalated.append(dict(base, quote=quote, ask=ASK))
            continue
        if it.get("liveness") == "cannot tell":
            deferred.append(dict(base, reason="liveness cannot tell at proposal time"))
            continue
        it["authorization"] = {"verdict": verdict, "quote": quote}
        shortlist.append(it)
    shortlist.sort(key=lambda i: (-(i.get("score") or 0), i["key"]))
    keys = [i["key"] for i in shortlist]
    return {"scope": scope, "budget": budget, "shortlist": shortlist, "review": keys[:budget], "next_review": keys[budget:],
            "escalated": escalated, "skipped": skipped, "deferred": deferred, "created_at": created_at}


def _t(s):
    return datetime.fromisoformat(s)


def decide(p, approvals, now, lookup, scope_now):
    """Returns {"answer", "reasons", "released", "per_posting", "fingerprint"}. lookup(key) -> live | gone | cannot tell."""
    fp, reasons, per = fingerprint(p), [], {}
    out = lambda answer: {"answer": answer, "reasons": reasons, "released": released, "per_posting": per, "fingerprint": fp}
    released = []
    for e in p.get("escalated", []):
        per[e["key"]] = "escalate"
    approves = [a for a in approvals if a.get("decision") == "approve" and a.get("fingerprint") == fp]
    if not approves:
        if any(a.get("decision") == "approve" for a in approvals):
            reasons.append("the approval on record is for a different proposal (the fingerprint differs)")
        else:
            reasons.append("no approval for this proposal")
        return out("refuse")
    a = max(approves, key=lambda x: _t(x["at"]))
    at = _t(a["at"])
    if a.get("approver") != OWNER or not a.get("interactive"):
        reasons.append("the approval was not given by the owner through the interactive command")
    if at - _t(p["scope"]["collected_at"]) > APPROVE_WINDOW:
        reasons.append("approved more than 48 h after the snapshot was collected")
    if now - at > VALID_FOR:
        reasons.append("the approval expired (older than 48 h)")
    if scope_now != p["scope"]:
        reasons.append("the scope changed since the proposal (boards, snapshot or filter version)")
    if any(r.get("decision") == "revoke" and r.get("fingerprint") == fp and _t(r["at"]) > at for r in approvals):
        reasons.append("the approval was revoked")
    if any(r.get("decision") == "approve" and r.get("fingerprint") != fp and _t(r["at"]) > at for r in approvals):
        reasons.append("a newer proposal was approved after this one")
    if reasons:
        return out("refuse")
    for k in p["review"]:
        per[k] = lookup(k)
    gone = [k for k in p["review"] if per[k] == "gone"]
    unsure = [k for k in p["review"] if per[k] not in ("live", "gone")]
    if gone:
        reasons.append("posting(s) gone since the approval: " + ", ".join(gone))
        return out("refuse")
    if unsure:
        reasons.append("liveness cannot tell for: " + ", ".join(unsure) + "; look again later")
        return out("defer")
    released = list(p["review"])
    if p.get("escalated"):
        reasons.append("held back, needs someone else: " + ", ".join(e["key"] for e in p["escalated"]))
    if p.get("next_review"):
        reasons.append(f"{len(p['next_review'])} posting(s) wait for the next review (attention budget {p['budget']})")
    return out("release")
