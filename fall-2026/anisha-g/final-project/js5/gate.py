"""The approval gate, built from APPROVAL.md (committed df60179) and tested against my expected answers (tests/test_gate.py).

A proposal = {run, run_date, scope: [boards], postings: [{id, title, location, text}]}. The text holds the description,
requirements and pay (APPROVAL.md §3). An approval = {approver, approved_at, expires_at, fingerprint}.

decide() returns APPROVE / REFUSE / DEFER / ESCALATE with every reason. Order (Claude Code's choice, not stated in
APPROVAL.md): any REFUSE reason wins; then ESCALATE; then DEFER; otherwise APPROVE."""
import hashlib, json, re
from datetime import datetime, timedelta

APPROVERS = {"Anisha"}                       # APPROVAL.md §2a: only I may approve
EXPIRY = timedelta(hours=24)                 # §1, §2c
LIVE_MAX_AGE = timedelta(hours=2)            # §2b
BUDGET = 5                                   # §6
ESCALATE_TO = "the university's international student office"   # §4c
WORK_AUTH = re.compile(r"authori[sz]ed to work|work authori[sz]ation|sponsor|visa\b|citizenship|security clearance|right to work", re.I)


EEO = re.compile(r"regardless of|without regard to|equal (employment )?opportunity", re.I)


def work_auth_mention(text):
    """A work-authorization word, ignoring sentences that are equal-opportunity statements (my scenario #12: "mentioning
    citizenship in an equal-opportunity statement does not mean there is a work authorization restriction")."""
    for sentence in re.split(r"(?<=[.!?])\s+", text):
        m = WORK_AUTH.search(sentence)
        if m and not EEO.search(sentence): return m.group(0)
    return None


def _norm(s):
    """§3: small formatting changes (extra spaces, line breaks) must not cancel a yes."""
    return re.sub(r"\s+", " ", s or "").strip()


def fingerprint(proposal):
    """§3: id, title, location, text (description, requirements, pay), run date and board scope."""
    canon = {"run_date": proposal["run_date"], "scope": sorted(proposal["scope"]),
             "postings": [{k: _norm(p.get(k)) for k in ("id", "title", "location", "text")} for p in proposal["postings"]]}
    return hashlib.sha256(json.dumps(canon, sort_keys=True, ensure_ascii=False).encode()).hexdigest()


def approve(proposal, approver, at):
    t = datetime.fromisoformat(at)
    return {"approver": approver, "approved_at": at, "expires_at": (t + EXPIRY).isoformat(timespec="seconds"),
            "fingerprint": fingerprint(proposal), "run": proposal["run"]}


def _key(a): return (a.get("approver"), a.get("approved_at"), a.get("fingerprint"))


def revoke(approval, reason, at):
    """Review finding #2 (Anisha, fcbaa11): after a failure the approval that was in force is revoked for good, so it can
    never be reused, even on a recovered proposal with the same fingerprint. Stored in state/revoked.jsonl."""
    return {"approver": approval.get("approver"), "approved_at": approval.get("approved_at"),
            "fingerprint": approval.get("fingerprint"), "reason": reason, "revoked_at": at}


def decide(proposal, approval, live, must_skip, now, budget=BUDGET, revoked=()):
    now_t = datetime.fromisoformat(now)
    ids = [p["id"] for p in proposal["postings"]]
    reviewed, pending = ids[:budget], ids[budget:]                       # §6: the rest waits, never auto-approved
    refuse, escalate, defer = [], [], []
    if approval.get("approver") not in APPROVERS: refuse.append(f"approver '{approval.get('approver')}' is not allowed (only {sorted(APPROVERS)})")
    if now_t > datetime.fromisoformat(approval["expires_at"]): refuse.append(f"approval expired at {approval['expires_at']}")
    for r in revoked:
        if _key(r) == _key(approval): refuse.append(f"this approval ({approval.get('approved_at')}) was revoked at {r['revoked_at']}: {r['reason']}; a fresh approval is required")
    if fingerprint(proposal) != approval.get("fingerprint"): refuse.append("the shortlist changed: fingerprint does not match the approved one")
    by_id = {p["id"]: p for p in proposal["postings"]}
    for pid in reviewed:
        if pid in must_skip: refuse.append(f"{pid} is on my must-skip list")
        chk = live.get(pid)
        if chk is None: defer.append(f"{pid}: never checked live")
        elif chk["result"] == "gone": refuse.append(f"{pid}: closed ({chk.get('detail', 'gone')} at {chk['at']})")
        elif chk["result"] != "live": defer.append(f"{pid}: live status could not be checked ({chk['result']})")
        elif now_t - datetime.fromisoformat(chk["at"]) > LIVE_MAX_AGE: defer.append(f"{pid}: last live check {chk['at']} is older than 2 hours")
        m = work_auth_mention(by_id[pid].get("text") or "")
        if m: escalate.append(f"{pid}: the posting mentions work authorization ('{m}')")
    decision = "REFUSE" if refuse else "ESCALATE" if escalate else "DEFER" if defer else "APPROVE"
    status = {pid: decision for pid in reviewed}
    status.update({pid: "DEFER" for pid in pending})
    return {"decision": decision, "reasons": {"refuse": refuse, "escalate": escalate, "defer": defer},
            "escalate_to": ESCALATE_TO if decision == "ESCALATE" else None,
            "reviewed": reviewed, "pending": pending, "status": status,
            "fingerprint_now": fingerprint(proposal), "fingerprint_approved": approval.get("fingerprint"), "at": now}
