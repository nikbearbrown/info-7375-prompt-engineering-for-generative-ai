"""Gate 1 and Gate 2 (packet/gates.md, Hemanth's D5), each bound to a SHA-256 fingerprint.

Gate 1: before anything leaves the computer. approve / refuse / defer.
Gate 2: before any math. approve / fix / refuse / defer; any change cancels the approval.
Defer: the run waits in the deferred list for 12 hours, then it is deleted (bill text included).
"Accept as read" replaces the person only in evaluation mode; the policy refuses it elsewhere.
"""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import shutil
from dataclasses import dataclass
from pathlib import Path

from .policy import Policy, Refused

DEFER_HOURS = 12


def fingerprint(obj) -> str:
    blob = obj if isinstance(obj, str) else json.dumps(obj, sort_keys=True, ensure_ascii=False)
    return hashlib.sha256(blob.encode()).hexdigest()


@dataclass
class Decision:
    choice: str            # approve | refuse | defer | fix
    who: str               # "person" or "accept as read (evaluation)"
    field: str = ""        # for fix
    value: str = ""        # for fix


def accept_as_read(policy: Policy, flagged: list[str] | None = None) -> Decision:
    """Evaluation stand-in for a person. It approves what was read; it cannot fix a flagged field,
    so a flagged form is refused and the run ends "can't verify" (no human to resolve it)."""
    policy.check_accept_as_read()
    if flagged:
        return Decision("refuse", "accept as read (evaluation): flagged, no person to fix")
    return Decision("approve", "accept as read (evaluation)")


class Approval:
    """A yes tied to one fingerprint. Using it for anything else is refused."""

    def __init__(self, gate: str, fp: str, decision: Decision):
        self.gate, self.fp, self.decision = gate, fp, decision
        self.at = dt.datetime.now().isoformat(timespec="seconds")

    def require(self, current_fp: str, policy: Policy) -> None:
        if self.decision.choice != "approve":
            policy._refuse(f"{self.gate}: no approval (decision was {self.decision.choice})")
        if current_fp != self.fp:
            policy._refuse(f"{self.gate}: content changed after approval (fingerprint {current_fp[:12]} != {self.fp[:12]})")

    def record(self) -> dict:
        d = self.decision
        return {"gate": self.gate, "fingerprint": self.fp, "choice": d.choice, "who": d.who,
                "field": d.field, "value": d.value, "at": self.at}


def gate2_view(fields: dict, flagged: list[str]) -> dict:
    """What the person sees at Gate 2 and what the fingerprint covers: values and quotes."""
    return {"fields": {k: {"value": v["value"], "quote": v["quote"]} for k, v in sorted(fields.items())},
            "flagged": sorted(flagged)}


# ---- the deferred list ----

def defer(run_dir: Path, state: dict) -> None:
    state.update(status="deferred", deferred_at=dt.datetime.now().isoformat(timespec="seconds"))
    (run_dir / "state.json").write_text(json.dumps(state, indent=1))


def deferred_runs(runs_root: Path, now: dt.datetime | None = None) -> list[dict]:
    now = now or dt.datetime.now()
    out = []
    for st in sorted(runs_root.glob("*/state.json")):
        s = json.loads(st.read_text())
        if s.get("status") == "deferred":
            left = dt.datetime.fromisoformat(s["deferred_at"]) + dt.timedelta(hours=DEFER_HOURS) - now
            out.append({"run_id": st.parent.name, "gate": s.get("deferred_at_gate"), "time_left": str(left).split(".")[0],
                        "expired": left.total_seconds() <= 0})
    return out


def purge_expired(runs_root: Path, now: dt.datetime | None = None) -> list[str]:
    """Delete deferred runs older than 12 hours, bill text included. Runs on every command."""
    gone = []
    for r in deferred_runs(runs_root, now):
        if r["expired"]:
            shutil.rmtree(runs_root / r["run_id"], ignore_errors=True)
            gone.append(r["run_id"])
    return gone


def check_resumable(runs_root: Path, run_id: str, policy: Policy, now: dt.datetime | None = None) -> dict:
    purge_expired(runs_root, now)
    st = runs_root / run_id / "state.json"
    if not st.exists():
        policy._refuse(f"run {run_id} is gone (expired after {DEFER_HOURS} hours, or never existed)")
    s = json.loads(st.read_text())
    if s.get("status") != "deferred":
        policy._refuse(f"run {run_id} is not deferred (status {s.get('status')})")
    return s
