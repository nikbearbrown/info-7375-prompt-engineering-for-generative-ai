"""The approval predicate (APPROVAL.md section 6), checked at release, not at review.

A decision counts for a posting only if every one of these holds:
  1. the approver is listed in config/approvers.json as a person with the right to approve
  2. the proposal file's bytes are canonical, and their SHA-256 equals the decision's fingerprint
  3. the scope in the decision equals the scope in the proposal
  4. now is before the decision's expiry (24 h after the yes, never past the proposal's own expiry)
  5. now is before the proposal's own expiry (48 h after its earliest source fetch)
  6. the decision has not been revoked
  7. the decision has not been used (approvals/used/<decision id>, created with an exclusive create)
  8. that posting's choice is exactly the string "approve" (not anything truthy)
Approvers are listed, not authenticated (the trust assumption in APPROVAL.md section 11).
Outcomes are recorded results, not errors.
"""
import json
import os
from pathlib import Path

from . import canon, paths

APPROVED, REFUSED, DEFERRED, ESCALATED = "APPROVED", "REFUSED", "DEFERRED", "ESCALATED"
STALE, EXPIRED, PAUSED, BLOCKED, NO_DECISION = "STALE", "EXPIRED", "PAUSED", "BLOCKED", "NO DECISION"
CHOICES = ("approve", "refuse", "defer")


def load_approvers(path=paths.APPROVERS):
    return json.loads(Path(path).read_text(encoding="utf-8"))["approvers"]


def may(approvers, name, right):
    a = approvers.get(name)
    return bool(a) and a.get("kind") == "person" and right in a.get("may", [])


def decisions(root=None):
    return paths.read_jsonl(Path(root or paths.ROOT) / "approvals" / "decisions.jsonl")


def revoked_ids(root=None):
    return {r["decision_id"] for r in paths.read_jsonl(Path(root or paths.ROOT) / "approvals" / "revocations.jsonl")}


def used(decision_id, root=None):
    return (Path(root or paths.ROOT) / "approvals" / "used" / decision_id).exists()


def mark_used(decision_id, note, root=None):
    """The exclusive create: two releases racing on one decision cannot both get here (check and mark are one step)."""
    path = paths.guarded(Path(root or paths.ROOT) / "approvals" / "used" / decision_id, root)
    path.parent.mkdir(parents=True, exist_ok=True)
    try:
        fd = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o644)
    except FileExistsError:
        return False
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        f.write(note + "\n")
    return True


def check(proposal_bytes, decision, now, approvers, revoked=(), is_used=False):
    """(outcome, reasons, approved keys). Pure: the caller passes the time, the approver list and the use state."""
    reasons = []
    proposal = json.loads(proposal_bytes)
    fp = canon.sha256_bytes(proposal_bytes)
    if not may(approvers, decision.get("approver"), "approve"):
        return REFUSED, [f"approver {decision.get('approver')!r} is not listed as a person who may approve"], []
    if canon.canonical(proposal) != proposal_bytes:
        return REFUSED, ["the proposal file is not in canonical form, so its bytes are not what was fingerprinted"], []
    if decision.get("fingerprint") != fp:
        return STALE, [f"the decision is for {str(decision.get('fingerprint'))[:12]}, the file is {fp[:12]}"], []
    if decision.get("scope") != proposal.get("scope"):
        return REFUSED, ["the scope in the decision is not the proposal's scope"], []
    if now >= paths.parse_iso(decision["expires_at"]):
        return EXPIRED, [f"the approval expired at {decision['expires_at']}"], []
    if not proposal.get("expires_at") or now >= paths.parse_iso(proposal["expires_at"]):
        return EXPIRED, [f"the proposal expired at {proposal.get('expires_at')}"], []
    if decision.get("decision_id") in set(revoked):
        return REFUSED, [f"decision {decision.get('decision_id')} was revoked"], []
    if is_used:
        return REFUSED, [f"decision {decision.get('decision_id')} was already used once"], []
    keys = [i["key"] for i in proposal.get("items", [])]
    choices = decision.get("items") or {}
    approved = [k for k in keys if isinstance(choices.get(k), str) and choices.get(k) == "approve"]
    for k in keys:
        c = choices.get(k)
        if c == "defer":
            reasons.append(f"{k}: deferred by the reviewer, stays blocked until reviewed again")
        elif c == "refuse":
            reasons.append(f"{k}: refused by the reviewer")
        elif c != "approve":
            reasons.append(f"{k}: no valid choice ({c!r}), not approved")
    if not approved:
        return REFUSED, reasons + ["no posting in this decision is approved"], []
    return APPROVED, reasons, approved


def decision_expiry(at, proposal):
    """24 h after the yes, never past the proposal's own expiry (my test 5: a changed proposal expiry cannot extend it,
    because the expiry is fixed in the decision and a changed proposal has a different fingerprint)."""
    mine = paths.plus_hours(at, paths.APPROVAL_HOURS)
    theirs = paths.parse_iso(proposal["expires_at"])
    return paths.iso(min(mine, theirs))


def stale_paths(proposal, root=None):
    """For a proposal with no decision of its own: the JSON paths that differ from the latest approved snapshot of the
    same run and batch (the STALE record names them)."""
    root = Path(root or paths.ROOT)
    best = None
    for d in decisions(root):
        snap = root / "approvals" / "snapshots" / f"{d['fingerprint']}.json"
        if not snap.exists():
            continue
        old = json.loads(snap.read_bytes())
        if (old.get("scope", {}).get("run"), old.get("scope", {}).get("batch")) == \
                (proposal.get("scope", {}).get("run"), proposal.get("scope", {}).get("batch")):
            best = (d, old)
    if not best:
        return None, []
    return best[0], canon.changed_paths(best[1], proposal)
