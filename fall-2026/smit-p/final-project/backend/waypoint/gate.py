"""Human gate: a decision is bound to the SHA-256 of exactly what the approver saw."""
import copy
import hashlib
import json
import uuid
from datetime import datetime, timezone

DECISIONS = {"approve": "approved", "refuse": "refused", "defer": "deferred"}


def _canon(x):
    if isinstance(x, dict):
        return {str(k): _canon(v) for k, v in x.items()}
    if isinstance(x, list):
        return [_canon(v) for v in x]
    return x


def digest(proposal) -> str:
    blob = json.dumps(_canon(proposal), sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(blob.encode("utf-8")).hexdigest()


def open_gate(proposal):
    return {"gate_id": uuid.uuid4().hex[:12], "sha256": digest(proposal), "proposal": copy.deepcopy(proposal)}


def decide(gate, decision, seen_sha256, by):
    if decision not in DECISIONS:
        raise ValueError(f"decision must be one of {sorted(DECISIONS)}, got {decision!r}")
    if not by or not str(by).strip():
        raise ValueError("a named person must decide")
    at = datetime.now(timezone.utc).isoformat(timespec="seconds")
    status = DECISIONS[decision] if seen_sha256 == gate["sha256"] == digest(gate["proposal"]) else "stale_view"
    return {"gate_id": gate["gate_id"], "status": status, "by": by, "at": at,
            "sha256": gate["sha256"], "seen_sha256": seen_sha256}
