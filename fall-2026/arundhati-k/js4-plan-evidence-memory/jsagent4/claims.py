"""S3 claim: what the agent says about each posting. This is the GENERATOR. Nothing here checks itself;
every claim carries the evidence it was built from so S4 can test it against the raw source.

Claim kinds (the ones I would rely on): live, new, location, remote, work_auth, pay.
"""
import re

REMOTE = re.compile(r"(?i)\bremote\b")
WORK_AUTH = re.compile(r"(?i)(sponsor|visa\b|work authori[sz]ation|authori[sz]ed to work|right to work|"
                       r"employment eligibility|immigration)")
# $120,000 - $150,000 · $120K–$150K · $120,000 to $150,000
PAY = re.compile(r"\$\s?(\d{1,3}(?:,\d{3})+|\d+(?:\.\d+)?)\s?([kK])?\s*(?:-|–|—|to)\s*\$?\s?"
                 r"(\d{1,3}(?:,\d{3})+|\d+(?:\.\d+)?)\s?([kK])?")


def _money(num, k):
    v = float(num.replace(",", ""))
    return int(v * 1000) if k else int(v)


def _sentence_around(body, start, end):
    left = max(body.rfind(".", 0, start), body.rfind("\n", 0, start)) + 1
    r1, r2 = body.find(".", end), body.find("\n", end)
    right = min(x for x in (r1 if r1 >= 0 else len(body), r2 if r2 >= 0 else len(body)))
    return body[left:right].strip()


def pay_claim(body):
    m = PAY.search(body or "")
    if not m:
        return {"kind": "pay", "value": None, "quote": None}
    lo, hi = _money(m.group(1), m.group(2)), _money(m.group(3), m.group(4) or m.group(2))
    return {"kind": "pay", "value": {"min": lo, "max": hi}, "quote": m.group(0).strip()}


def work_auth_claim(body):
    m = WORK_AUTH.search(body or "")
    if not m:
        return {"kind": "work_auth", "value": "silent", "quote": None}
    return {"kind": "work_auth", "value": "mentions", "quote": _sentence_around(body, m.start(), m.end())}


def _new_claim(seen_before, gap):
    if seen_before:
        return {"kind": "new", "value": False, "quote": None, "basis": "in memory before this run"}
    if gap:  # not in memory only because the board failed: we cannot tell new from already there
        return {"kind": "new", "value": "returning after an unverified gap", "quote": None,
                "basis": f"not in memory, but board {gap['board']} failed on {gap['failed_on']}; last successful "
                         f"snapshot: {gap['last_success'] or 'none'}"}
    return {"kind": "new", "value": True, "quote": None, "basis": "not in memory before this run"}


def claims_for(posting, listed_today, seen_before, gap=None):
    """listed_today: the posting is in today's board listing. seen_before: memory had it before today.
    gap: memory.gap() for this posting's board, if its last run failed (PLAN s4 rule added 2026-11-30)."""
    pid = posting["id"]
    loc = posting.get("location") or ""
    remote_from = "location field" if REMOTE.search(loc) else ("workplace field" if posting.get("workplace") else None)
    remote_val = bool(REMOTE.search(loc)) or (posting.get("workplace") or "").lower() == "remote"
    out = [
        {"kind": "live", "value": bool(listed_today and posting.get("listed", True)), "quote": None,
         "basis": "present in today's board listing"},
        _new_claim(seen_before, gap),
        {"kind": "location", "value": loc, "quote": loc, "basis": "location field"},
        {"kind": "remote", "value": remote_val, "quote": None, "basis": remote_from or "no remote word"},
    ]
    if posting.get("has_body"):
        out += [work_auth_claim(posting["body"]), pay_claim(posting["body"])]
    else:  # PLAN s4: missing source evidence -> unknown claim, not an invented answer
        out += [{"kind": "work_auth", "value": "unknown", "quote": None, "basis": "posting has no text"},
                {"kind": "pay", "value": "unknown", "quote": None, "basis": "posting has no text"}]
    for c in out:
        c["posting"] = pid
    return out
