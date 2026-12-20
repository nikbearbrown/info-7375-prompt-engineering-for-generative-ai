"""Human gates G1 and G2 (CONTRACT.md section 8).

A gate has three steps, run by a person, not by the loop:

1. `show`: print exactly what is being decided on, and its fingerprint.
2. `decide`: the person types the decision, their name, a reason, and the first
   12 characters of the fingerprint they were shown. That typed prefix is what binds
   the decision to what they saw.
3. The loop calls `require_approved` before acting. It recomputes the fingerprint of
   what it is about to do; if it differs from the approved one, it does nothing.
"""

from __future__ import annotations

import datetime as dt
import hashlib
import json
from pathlib import Path

from .errors import GateBlocked
from .policy import Policy

DECISIONS = ("approve", "refuse", "defer")
PREFIX = 12


def fingerprint(payload) -> str:
    blob = json.dumps(payload, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
    return hashlib.sha256(blob.encode("utf-8")).hexdigest()


def request_path(out: Path, gate: str) -> Path:
    return out / f"{gate.lower()}-request.json"


def record_path(out: Path, gate: str) -> Path:
    return out / f"gate-{gate.lower()}.json"


def write_request(policy: Policy, out: Path, gate: str, title: str, payload) -> str:
    fp = fingerprint(payload)
    policy.write_text(
        request_path(out, gate),
        json.dumps({"gate": gate, "title": title, "fingerprint": fp, "payload": payload},
                   indent=2, ensure_ascii=False) + "\n",
    )
    return fp


def show(out: Path, gate: str) -> str:
    req = json.loads(request_path(out, gate).read_text(encoding="utf-8"))
    lines = [f"Gate {req['gate']}: {req['title']}", ""]
    lines.append(json.dumps(req["payload"], indent=2, ensure_ascii=False))
    lines += ["", f"fingerprint: {req['fingerprint']}",
              f"To decide, type the first {PREFIX} characters of this fingerprint."]
    return "\n".join(lines)


def decide(policy: Policy, out: Path, gate: str, decision: str, approver: str,
           reason: str, typed_prefix: str, recheck_after: str | None = None) -> dict:
    if decision not in DECISIONS:
        raise GateBlocked(f"decision must be one of {DECISIONS}")
    if not approver.strip() or not reason.strip():
        raise GateBlocked("an approver name and a reason are required")
    if decision == "defer" and not recheck_after:
        raise GateBlocked("defer needs --recheck-after")
    req = json.loads(request_path(out, gate).read_text(encoding="utf-8"))
    if len(typed_prefix) < PREFIX or not req["fingerprint"].startswith(typed_prefix):
        raise GateBlocked(
            "the typed fingerprint does not match the request on disk; "
            f"run `show {gate.lower()}` again and read what you are deciding on"
        )
    record = {
        "gate": gate, "decision": decision, "approver": approver, "reason": reason,
        "fingerprint": req["fingerprint"], "typed_prefix": typed_prefix,
        "recheck_after": recheck_after,
        "decided_at": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
    }
    policy.write_text(record_path(out, gate), json.dumps(record, indent=2) + "\n")
    return record


def status(out: Path, gate: str, payload) -> tuple[str, dict | None]:
    """'approved', 'refused', 'deferred', 'stale' (approved something else), or 'pending'."""
    path = record_path(out, gate)
    if not path.exists():
        return "pending", None
    record = json.loads(path.read_text(encoding="utf-8"))
    if record["fingerprint"] != fingerprint(payload):
        return "stale", record
    return {"approve": "approved", "refuse": "refused", "defer": "deferred"}[
        record["decision"]], record


def require_approved(out: Path, gate: str, payload) -> dict:
    state, record = status(out, gate, payload)
    if state != "approved":
        raise GateBlocked(f"gate {gate} is {state}")
    return record
