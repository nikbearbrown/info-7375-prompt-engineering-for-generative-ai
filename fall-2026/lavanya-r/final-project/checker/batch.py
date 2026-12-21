"""Batch gate: one screen and one approval for a set of fixtures.

Lavanya R's batch rule (notes/2026-12-15-fixture-plan-v1.md, section 2): one approval covers
the exact reviewed versions of all fixtures shown on the gate screen. Each fixture still gets
its own container and budgets, and its clock starts when its run starts. Any changed fixture
requires fresh approval.

Binding: each fixture's packet (README hash, steps, image, environment, permissions, limits)
has its own fingerprint, as for a single gate. The batch fingerprint hashes the batch name and
every fixture's name and fingerprint, so the code the approver types covers the whole screen.
The approval stores each fixture's fingerprint, so before a fixture runs, the code checks that
fixture against exactly what was approved.

Confirmed by Lavanya R (notes/2026-12-19-answer-key-decisions.md, 6a): a change to one fixture
blocks only that fixture, as long as the other fixtures and their settings remain identical.
"""
import hashlib
import json
from datetime import datetime, timezone

from .gate import CHOICES, GateError, fingerprint, step_table

# What each environment means, as shown on the gate screen.
ENVIRONMENTS = {
    "none": "no network at all",
    "index-up": "internal network with only the local package index (pypi.local); no internet",
    "index-down": "internal network with the local package index switched off (simulated outage); no internet",
}


def build_batch(name, entries):
    """entries: dicts with name, fixture, environment, packet (from gate.build_packet)."""
    fixtures = []
    for e in entries:
        if e["environment"] not in ENVIRONMENTS:
            raise GateError(f"unknown environment {e['environment']!r} for {e['name']}")
        if e["packet"]["network"] != e["environment"]:
            raise GateError(f"{e['name']}: packet network does not match its environment")
        fixtures.append({**e, "fingerprint": fingerprint(e["packet"])})
    return {"batch": name, "fixtures": fixtures}


def batch_fingerprint(batch):
    core = {"batch": batch["batch"],
            "fixtures": [[e["name"], fingerprint(e["packet"])] for e in batch["fixtures"]]}
    return hashlib.sha256(json.dumps(core, sort_keys=True).encode()).hexdigest()


def render_batch(batch, fp):
    first = batch["fixtures"][0]["packet"]
    L = first["limits"]
    out = [f"# Batch gate: approve, refuse or defer the `{batch['batch']}` batch",
           "",
           f"**Code to type: `{fp[:8]}`** (batch fingerprint {fp})",
           "",
           f"One approval covers exactly the {len(batch['fixtures'])} fixtures below. Each runs once, in its own",
           "container, with its own budget and clock. A fixture that changes after approval needs a fresh approval.",
           "",
           f"- Docker image: `{first['image']}`",
           f"- limits per fixture: {L['max_steps']} steps, {L['max_calls']} Claude calls, {L['max_seconds'] // 60} minutes",
           "- permissions (refused or enforced):"] + [f"  - {p}" for p in first["permissions"]]
    for e in batch["fixtures"]:
        p = e["packet"]
        out += ["", f"## {e['name']}", "",
                f"- README: `{p['readme_path']}` (sha256 {p['readme_sha256'][:16]}…)",
                f"- network: {ENVIRONMENTS[e['environment']]}",
                f"- fixture fingerprint: `{e['fingerprint'][:8]}`", ""] + step_table(p)
    out += ["", "Approve runs exactly this. Refuse ends without running anything. Defer pauses until you decide."]
    return "\n".join(out) + "\n"


def record_batch(decision, batch, fp, typed_code, approver, now=None):
    if decision not in CHOICES:
        raise GateError(f"choice must be one of {CHOICES}, got {decision!r}")
    if batch_fingerprint(batch) != fp:
        raise GateError("the batch does not match the fingerprint shown")
    if typed_code != fp[:8]:
        raise GateError("the typed code does not match the code on the screen; nothing recorded")
    return {"decision": decision, "fingerprint": fp, "batch": batch["batch"], "approver": approver,
            "at": (now or datetime.now(timezone.utc)).isoformat(timespec="seconds"),
            "fixtures": {e["name"]: e["fingerprint"] for e in batch["fixtures"]},
            "used": {e["name"]: False for e in batch["fixtures"]}}


def check_fixture_before_run(approval, name, packet_now):
    if approval["decision"] == "refuse":
        raise GateError("refused at the gate: nothing will run")
    if approval["decision"] == "defer":
        raise GateError("deferred at the gate: nothing runs until the approver decides")
    if name not in approval["fixtures"]:
        raise GateError(f"{name} was not on the approved gate screen")
    if fingerprint(packet_now) != approval["fixtures"][name]:
        raise GateError(f"{name} changed since approval (README, commands, environment, image, permissions "
                        "or limits); it needs a fresh approval")
    if approval["used"].get(name):
        raise GateError(f"{name} already ran under this approval; approve again to run it again")


def mark_fixture_used(approval, name):
    approval["used"][name] = True
    return approval
