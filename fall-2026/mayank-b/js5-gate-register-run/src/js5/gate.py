"""The approval gate (APPROVAL.md §2, §4). Decision records, the predicate, revocation, atomic consumption.

The predicate takes `now` as an argument and never reads the clock (Ch13 L209). It returns
(ok, reasons): ok is True only when every condition holds; reasons lists every condition that failed.
A True means "this record has the right shape and is bound to this content", not that a person understood it.
"""
from __future__ import annotations

import json
import os
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path

APPROVER = "Mayank Bhadrasen"          # G2: the only name that may approve
EXPIRY = timedelta(hours=24)           # G3
OUTCOMES = ("approve", "refuse", "defer", "escalate")
ESCALATE_TO = ("OGS", "TA")            # G5


class GateError(Exception):
    pass


def parse_utc(s: str) -> datetime:
    if not isinstance(s, str) or not s.endswith("Z"):
        raise GateError(f"time must be ISO-8601 UTC ending in Z: {s!r}")
    return datetime.strptime(s, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)


def fmt_utc(d: datetime) -> str:
    return d.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def make_decision(*, proposal_id: str, fingerprint: str, outcome: str, approver: str, decided_at: datetime,
                  confirm: str = "", how: str = "", reason: str = "", escalate_to: str | None = None,
                  recorded_by: str = "", simulated: bool = False) -> dict:
    if outcome not in OUTCOMES:
        raise GateError(f"outcome must be one of {OUTCOMES}")
    if outcome == "escalate" and escalate_to not in ESCALATE_TO:
        raise GateError(f"escalate needs --to one of {ESCALATE_TO}")
    if outcome in ("refuse", "defer", "escalate") and not reason.strip():
        raise GateError(f"{outcome} needs a reason (deferral: the condition that would end it)")
    return {
        "decision_id": f"D-{decided_at.strftime('%Y%m%dT%H%M%SZ')}-{uuid.uuid4().hex[:8]}",
        "proposal_id": proposal_id, "fingerprint": fingerprint, "confirm": confirm,
        "outcome": outcome, "approved": outcome == "approve", "approver": approver,
        "decided_at": fmt_utc(decided_at), "expires_at": fmt_utc(decided_at + EXPIRY) if outcome == "approve" else None,
        "reason": reason, "escalate_to": escalate_to, "how": how, "recorded_by": recorded_by,
        "simulated": simulated,
    }


def precheck(decision: dict | None, now: datetime, *, revoked: bool, used: bool, allow_simulated: bool = False) -> list[str]:
    """Every condition that needs no network: run BEFORE the fresh fetch, so a dead approval costs zero requests
    (Mayank's audit prediction, 2026-12-13). Returns the failed conditions; empty means 'go on to the fresh check'."""
    if decision is None:
        return ["no decision: silence or a timeout authorizes nothing"]
    bad = []
    if decision.get("outcome") != "approve":
        bad.append(f"outcome is {decision.get('outcome')!r}, not 'approve'")
    if decision.get("approved") is not True:                       # exactly True: not "yes", not 1, not "no"
        bad.append(f"approved is {decision.get('approved')!r}, not the boolean true")
    if decision.get("approver") != APPROVER:
        bad.append(f"approver {decision.get('approver')!r} may not approve (only {APPROVER!r})")
    if decision.get("simulated") is not False and not allow_simulated:   # review finding 1
        bad.append("simulated is not the boolean false: a test fixture cannot authorize a real write")
    fp = decision.get("fingerprint")
    if not isinstance(fp, str) or len(fp) != 64:
        bad.append("decision has no 64-hex fingerprint")
    if decision.get("confirm") != (fp or "")[:12] or not decision.get("confirm"):
        bad.append("confirm is not the first 12 characters of the approved fingerprint")
    try:
        decided = parse_utc(decision.get("decided_at"))
        deadline = decided + EXPIRY
        if decision.get("expires_at"):                             # review finding 12: the earlier of the two wins
            deadline = min(deadline, parse_utc(decision["expires_at"]))
        if decided > now:
            bad.append(f"decided_at {decision.get('decided_at')} is in the future: refused, not trusted")
        elif not now < deadline:
            bad.append(f"expired: approvals last 24h after {decision.get('decided_at')} (deadline {fmt_utc(deadline)})")
    except GateError as e:
        bad.append(str(e))
    if revoked:
        bad.append("revoked")
    if used:
        bad.append("already used: an approval authorizes one write")
    return bad


def predicate(decision: dict | None, fresh_fingerprint: str, now: datetime, *, revoked: bool, used: bool,
              allow_simulated: bool = False) -> tuple[bool, list[str]]:
    """APPROVAL.md §2 conditions 1-7 (7 is checked again atomically by consume()), plus the 2026-12-14 gap fixes."""
    bad = precheck(decision, now, revoked=revoked, used=used, allow_simulated=allow_simulated)
    if decision is not None and decision.get("fingerprint") != fresh_fingerprint:
        bad.append("fingerprint mismatch: the proposal changed since it was approved")
    return (not bad), bad


def consumed_path(root, decision_id: str) -> Path:
    return Path(root) / "state" / "consumed" / decision_id


def release(root, decision_id: str) -> None:
    """Undo our own consumption when the write itself was refused (review finding 11): nothing was written."""
    consumed_path(root, decision_id).unlink()


def consume(root, decision_id: str, note: dict) -> bool:
    """Atomic single use: O_CREAT|O_EXCL creates the marker or fails. True only for the first caller."""
    p = consumed_path(root, decision_id)
    p.parent.mkdir(parents=True, exist_ok=True)
    try:
        fd = os.open(p, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o644)
    except FileExistsError:
        return False
    with os.fdopen(fd, "w") as f:
        json.dump(note, f)
    return True


def is_used(root, decision_id: str) -> bool:
    return consumed_path(root, decision_id).exists()


def revoked_path(root, decision_id: str) -> Path:
    return Path(root) / "decisions" / f"{decision_id}.revoked.json"


def is_revoked(root, decision_id: str) -> bool:
    return revoked_path(root, decision_id).exists()
