"""The approval gate from APPROVAL.md.

An approval counts only if all seven conditions hold at the effect boundary, when approved/<id>.md is
written. check() returns the reason codes that fail; [] means it counts. The time is always passed in.
A fingerprint binds a decision to content and scope; nothing here binds it to a person.
"""
import hashlib
import json
import os
import re
import threading
from datetime import datetime
from pathlib import Path

from agent5 import attention

APPROVER = "Nishant U"
PREFIX_LEN = 12
SAFE_ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$")
REQUIRED = {
    "refuse": ("reason",),
    "defer": ("condition", "checker", "by"),
    "escalate": ("to", "question"),
}
_log_lock = threading.Lock()


class GateRefused(Exception):
    def __init__(self, reasons):
        self.reasons = list(reasons)
        super().__init__("gate refused: " + ", ".join(self.reasons))


class Paused(Exception):
    pass


# --- content binding ---------------------------------------------------------------------------
def fingerprint(proposal):
    """SHA-256 of the whole proposal, canonical JSON. Every field counts, not a named subset."""
    if not isinstance(proposal, dict):
        raise ValueError("a proposal must be a dict")
    encoded = json.dumps(proposal, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


# --- files and time ------------------------------------------------------------------------------
def approved_dir(root):
    return Path(root) / "approved"


def outcomes_path(root):
    return approved_dir(root) / "outcomes.jsonl"


def paused(root):
    return (Path(root) / "PAUSE").exists()


def require_not_paused(root):
    if paused(root):
        raise Paused(f"{Path(root) / 'PAUSE'} exists: runs and approvals refuse until it is removed")


def safe_id(decision_id):
    return isinstance(decision_id, str) and bool(SAFE_ID.match(decision_id)) and ".." not in decision_id


def _aware(now):
    if not isinstance(now, datetime) or now.tzinfo is None:
        raise ValueError("now must be a timezone-aware datetime, passed in")
    return now


def _parse(ts):
    t = datetime.fromisoformat(ts)
    if t.tzinfo is None:
        raise ValueError(f"time without a zone: {ts!r}")
    return t


def _append(root, rec):
    path = outcomes_path(root)
    path.parent.mkdir(parents=True, exist_ok=True)
    line = json.dumps(rec, sort_keys=True, ensure_ascii=False) + "\n"
    with _log_lock, open(path, "a", encoding="utf-8") as f:
        f.write(line)


def read_outcomes(root):
    path = outcomes_path(root)
    if not path.exists():
        return []
    return [json.loads(x) for x in path.read_text(encoding="utf-8").splitlines() if x.strip()]


def revoked_ids(root):
    return {r.get("decision_id") for r in read_outcomes(root) if r.get("outcome") == "revoke"}


# --- the predicate -------------------------------------------------------------------------------
def check(proposal, decision, now, root):
    """Reason codes for every failed condition, in a fixed order; [] means the approval counts."""
    _aware(now)
    d = decision if isinstance(decision, dict) else {}
    reasons = []
    if paused(root):
        reasons.append("paused")
    did = d.get("decision_id")
    id_ok = safe_id(did)
    if not id_ok:
        reasons.append("decision_id")
    # 1. approved is the boolean True
    if d.get("approved") is not True:
        reasons.append("approved")
    # 2. the approver is exactly "Nishant U"
    if not (isinstance(d.get("approver"), str) and d["approver"] == APPROVER):
        reasons.append("approver")
    # 3. the typed prefix matches the fingerprint the approver was shown
    shown, typed = d.get("fingerprint"), d.get("typed_prefix")
    if not (isinstance(shown, str) and isinstance(typed, str) and len(typed) == PREFIX_LEN
            and typed == shown[:PREFIX_LEN]):
        reasons.append("prefix")
    # 4. the recorded fingerprint equals a fresh one, taken now
    if shown != fingerprint(proposal):
        reasons.append("fingerprint")
    # 5. now is before the expiry
    try:
        if not now < _parse(proposal["expires_at"]):
            reasons.append("expired")
    except (KeyError, TypeError, ValueError):
        reasons.append("expired")
    # 6. not revoked; 7. not used
    if id_ok:
        if did in revoked_ids(root):
            reasons.append("revoked")
        if (approved_dir(root) / f"{did}.md").exists():
            reasons.append("used")
    return reasons


# --- the effect ----------------------------------------------------------------------------------
def consume(path, text):
    """Create the file atomically: exclusive create, so a second writer gets FileExistsError."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_BINARY", 0), 0o644)
    with os.fdopen(fd, "wb") as f:
        f.write(text.encode("utf-8"))


def render(proposal, decision, now, recheck_replay=None):
    fp = fingerprint(proposal)
    sim = ([f"**SIMULATED: the re-check was served from the replay manifest `{recheck_replay}`, not a live re-check. "
            "This is not a real shortlist.** (final audit A5, 2026-12-18)", ""] if recheck_replay else [])
    lines = [
        f"# Approved shortlist {decision['decision_id']}" + (" (SIMULATED)" if recheck_replay else ""),
        "",
        *sim,
        "The shortlist for Nishant U to act on. The agent never applies, emails, messages or logs in;",
        "nothing here is sent by the agent.",
        "",
        f"- Approver: {decision['approver']}" + (" (SIMULATED decision, a test fixture)" if decision.get("simulated") else ""),
        f"- Written at: {now.isoformat()}",
        f"- Fingerprint: {fp}",
        f"- Run: {proposal.get('run_id')} ({proposal.get('run_date')})",
        f"- Scope: {', '.join((proposal.get('scope') or {}).get('boards', []))}",
        f"- Created: {proposal.get('created_at')}; expires: {proposal.get('expires_at')}",
        "",
        "| # | Key | Title | Location | Status | Last seen | Claims |",
        "|---|---|---|---|---|---|---|",
    ]
    for i, e in enumerate(proposal.get("entries", []), 1):
        claims = "; ".join(f"{c.get('claim')}={c.get('verdict')}" for c in e.get("claims", []))
        cells = [str(i), e.get("key"), e.get("title"), e.get("location"), e.get("status"), e.get("last_seen"), claims]
        lines.append("| " + " | ".join(str(c).replace("|", "/") for c in cells) + " |")
    lines += ["", "The full proposal, every claim with its evidence, is the one this fingerprint was computed over.", ""]
    return "\n".join(lines)


def write_approved(root, proposal, decision, now, recheck_replay=None):
    """Write approved/<decision_id>.md once, only if check() returns nothing at this moment. With
    recheck_replay (a manifest path), the file and its record are labelled SIMULATED (final audit A5)."""
    reasons = check(proposal, decision, now, root)
    if reasons:
        raise GateRefused(reasons)
    folder = approved_dir(root)
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / f"{decision['decision_id']}.md"
    if path.resolve().parent != folder.resolve():
        raise GateRefused(["decision_id"])
    try:
        consume(path, render(proposal, decision, now, recheck_replay))
    except FileExistsError:
        raise GateRefused(["used"])
    _append(root, {"outcome": "approve", "at": now.isoformat(), "fingerprint": fingerprint(proposal),
                   "decision_id": decision["decision_id"], "approver": decision["approver"],
                   "simulated": bool(decision.get("simulated")) or bool(recheck_replay),
                   "recheck_mode": "replay" if recheck_replay else "live", "file": f"approved/{path.name}"})
    return path


def log_apply(root, now, decision_id, result, reasons, fresh_fingerprint=None, recorded_fingerprint=None,
              proposal_fingerprint=None, fresh_batch_keys=(), approver=None, recheck=None,
              simulated=False, recheck_mode=None):
    """Append one "apply" record for every apply attempt, approved or refused (added 2026-12-12 after the
    controlled failure, whose refusal was only printed). Not a refusal of any key, not a revocation."""
    _aware(now)
    if result not in ("approved", "refused"):
        raise ValueError(f"apply result must be approved or refused; got {result!r}")
    rec = {"outcome": "apply", "result": result, "at": now.isoformat(), "decision_id": decision_id,
           "reasons": list(reasons), "fresh_fingerprint": fresh_fingerprint,
           "recorded_fingerprint": recorded_fingerprint, "proposal_fingerprint": proposal_fingerprint,
           "fresh_batch_keys": list(fresh_batch_keys), "approver": approver,
           "simulated": bool(simulated), "recheck_mode": recheck_mode}   # final audit A5: replay = SIMULATED
    if recheck is not None:
        rec["recheck"] = recheck           # CONTRACT-FINAL.md item 1: the live re-check, per posting
    _append(root, rec)
    return rec


# --- recording an approval decision (shared by `approve` and the review page) ---------------------------
def record_approval(root, proposal, proposal_file, decision_id, approver, typed_prefix, budget, now, extra=None):
    """Record a decision against the batch as reviewed: approved/decisions/<id>.json, bound to the batch
    fingerprint shown and the prefix typed. Writes no approved/<id>.md (apply does). `extra` adds fields
    (the review page: shown_on, page_fingerprint, views, opened_keys). Raises ValueError for an unsafe id
    and FileExistsError if the id is already recorded."""
    _aware(now)
    if not safe_id(decision_id):
        raise ValueError(f"decision_id {decision_id!r} is not a safe file name")
    shown = attention.batch(proposal, budget)
    decision = {"decision_id": decision_id, "approved": True, "approver": approver,
                "typed_prefix": typed_prefix, "fingerprint": fingerprint(shown),
                "proposal_fingerprint": fingerprint(proposal),
                "recorded_at": now.isoformat(), "proposal_file": str(proposal_file),
                "run_id": proposal["run_id"], "created_at": proposal["created_at"],
                "budget": budget, "batch_keys": [e["key"] for e in shown["entries"]]}
    decision.update(extra or {})
    rec = approved_dir(root) / "decisions" / f"{decision_id}.json"
    consume(rec, json.dumps(decision, indent=2, sort_keys=True) + "\n")
    return rec, decision


# --- the other outcomes --------------------------------------------------------------------------
def _require_him(who):
    if not (isinstance(who, str) and who == APPROVER):
        raise ValueError(f"only {APPROVER!r} may decide; got {who!r}")


def _check_entries(proposal, entries):
    """defer --entries (audit B3, 2026-12-12): a non-empty list of keys, every one an entry of the proposal."""
    if not (isinstance(entries, list) and entries and all(isinstance(k, str) and k for k in entries)):
        raise ValueError("entries must be a non-empty list of posting keys")
    known = {e.get("key") for e in proposal.get("entries", [])}
    unknown = [k for k in entries if k not in known]
    if unknown:
        raise ValueError(f"not entries of this proposal: {', '.join(unknown)}")


def record(root, outcome, proposal, now, budget=attention.BUDGET, **details):
    """Refuse, defer or escalate: a recorded outcome with time, who decided (decided_by, only "Nishant U"),
    the whole-proposal fingerprint and the reviewed batch's fingerprint. Not an error."""
    _aware(now)
    if outcome not in REQUIRED:
        raise ValueError(f"unknown outcome {outcome!r}; expected one of {sorted(REQUIRED)}")
    _require_him(details.get("decided_by"))
    missing = [k for k in REQUIRED[outcome] if not (isinstance(details.get(k), str) and details[k].strip())]
    if missing:
        raise ValueError(f"{outcome} needs {', '.join(missing)}")
    if outcome == "defer" and "entries" in details:
        _check_entries(proposal, details["entries"])
    batch = attention.batch(proposal, budget)
    rec = {"outcome": outcome, "at": now.isoformat(), "fingerprint": fingerprint(proposal),
           "batch_fingerprint": fingerprint(batch), "batch_keys": [e["key"] for e in batch["entries"]], **details}
    _append(root, rec)
    return rec


def revoke(root, decision_id, by, reason, now):
    """Withdraw a decision. Only "Nishant U" may revoke. Carries the decision's fingerprints when its
    record exists in approved/decisions/."""
    _aware(now)
    if not safe_id(decision_id):
        raise ValueError(f"not a decision id: {decision_id!r}")
    _require_him(by)
    if not (isinstance(reason, str) and reason.strip()):
        raise ValueError("revoke needs reason")
    rec = {"outcome": "revoke", "at": now.isoformat(), "decision_id": decision_id, "by": by, "decided_by": by,
           "reason": reason}
    dpath = approved_dir(root) / "decisions" / f"{decision_id}.json"
    if dpath.is_file():
        d = json.loads(dpath.read_text(encoding="utf-8"))
        rec["batch_fingerprint"] = d.get("fingerprint")
        if d.get("proposal_fingerprint"):
            rec["fingerprint"] = d["proposal_fingerprint"]
    _append(root, rec)
    return rec
