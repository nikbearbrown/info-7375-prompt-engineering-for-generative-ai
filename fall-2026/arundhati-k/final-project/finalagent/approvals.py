"""Signed approvals (G9). Built 2026-12-19 for reviewer finding #1 (evidence/review/critique-2026-12-19.md), the
improvement Arundhati chose: "editing the approvals log cannot create an approval or extend its validity."

`record` is what `run.py decide` calls. It runs the JS5 checks (only arundhati-k, typed fingerprint prefix, proposal
unchanged and not expired — jsagent5/gate.py record_decision, unchanged), then appends the line with the typed prefix
and an HMAC-SHA256 signature made with a key kept OUTSIDE the repository (KEY_PATH, mode 600, created on first use).

`verify` is what `act` checks first. An approval counts only if its line's signature matches under that key, the
approver is the owner, the typed prefix matches the fingerprint, the line's expiry equals the PROPOSAL's expiry, and
now is before the proposal's expiry (the proposal is inside the fingerprint; the log line is not trusted for it).

Limit, stated plainly: this stops a hand-typed or edited log line. Someone with full access to my account could read
the key or change the code; that is outside what a file check can stop.
"""
import hashlib
import hmac
import json
import os
import secrets
import tempfile
from datetime import datetime
from pathlib import Path

from jsagent5 import gate

KEY_PATH = Path.home() / ".config" / "info7375-final" / "approval.key"


def ensure_key(path=KEY_PATH):
    """Create the signing key (32 random bytes, hex) with mode 600 if it does not exist; return its bytes."""
    path = Path(path)
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(fd, "w") as f:
            f.write(secrets.token_hex(32))
    return path.read_text().strip().encode()


def _sign(rec, key):
    body = {k: v for k, v in rec.items() if k != "sig"}
    return hmac.new(key, gate._canon(body).encode(), hashlib.sha256).hexdigest()


def record(proposal, decision, approver, typed, now, log_path, key_path=KEY_PATH, note=""):
    """Validate with the unchanged JS5 record_decision (written to a scratch file), then append a signed line."""
    with tempfile.TemporaryDirectory() as d:
        rec = gate.record_decision(proposal, decision, approver, typed, now, Path(d) / "check.jsonl", note=note)
    rec = dict(rec, typed=typed)
    rec["sig"] = _sign(rec, ensure_key(key_path))
    log_path = Path(log_path)
    log_path.parent.mkdir(parents=True, exist_ok=True)
    with log_path.open("a", encoding="utf-8") as f:
        f.write(gate._canon(rec) + "\n")
    return rec


def verify(proposal, log_path, now, key_path=KEY_PATH):
    """Reasons (each starting 'G9') why the latest decision for this proposal does not count; [] if it does."""
    key_path = Path(key_path)
    if not key_path.exists():
        return [f"G9 no approval key at {key_path}: no approval can be verified (decide creates it)"]
    key = key_path.read_text().strip().encode()
    fp = proposal.get("fingerprint")
    mine = [r for r in gate.read_log(log_path) if r.get("fingerprint") == fp]
    if not mine:
        return [f"G9 no decision recorded for {str(fp)[:8]}"]
    last = mine[-1]
    out = []
    if not hmac.compare_digest(str(last.get("sig", "")), _sign(last, key)):
        out.append("G9 approval line is not signed by decide (hand-written or edited): it does not count")
    if last.get("approver") != gate.OWNER:
        out.append(f"G9 approver {last.get('approver')!r} is not {gate.OWNER}")
    if last.get("typed") != str(fp)[:8]:
        out.append("G9 typed fingerprint prefix missing or wrong")
    if last.get("expires_at") != proposal["expires_at"]:
        out.append("G9 log line's expiry differs from the proposal's: the proposal's expiry is the one that counts")
    if now >= datetime.fromisoformat(proposal["expires_at"]):
        out.append(f"G9 proposal expired at {proposal['expires_at']} (expiry taken from the proposal)")
    return out
