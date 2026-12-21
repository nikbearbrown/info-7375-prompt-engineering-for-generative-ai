"""The human gate, bound to what the approver saw.

Lavanya R's gate rules (notes/2026-12-15-loop-and-gate-rules.md, items 4-6): the approver
sees the README version, exact commands and lines, order, dependencies, preflight findings,
image, permissions, network and limits. Approve runs; refuse ends without running; defer
pauses. An approval covers one run of exactly what was shown: any change to the README,
commands, dependencies, image, permissions or limits makes it invalid.

Binding: everything shown is hashed into a fingerprint. To record a choice, the approver
types the first 8 characters of the fingerprint shown on the screen, so the record proves
which screen they answered.
"""
import hashlib
import json
from datetime import datetime, timezone

from .verdicts import preflight

CHOICES = ("approve", "refuse", "defer")
SANDBOX_RULES = ["no host folders mounted (the fixture is copied in)",
                 "no host environment variables passed in",
                 "container deleted when the run ends",
                 "when a step fails, Claude is sent its output, the README lines around it, the "
                 "working directory and the project's file paths (up to 200; names only, no contents)"]


class GateError(RuntimeError):
    pass


def build_packet(readme_path, readme_text, steps, policy, image, network, limits):
    rows = []
    for k, s in enumerate(steps):
        pre = preflight(s, policy)
        rows.append({
            "id": s.id, "readme_line": s.readme_line, "text": s.text, "command": s.command,
            "promised_output": s.promised_output, "independent": s.independent,
            "depends_on": None if (k == 0 or s.independent) else steps[k - 1].id,
            "preflight": None if pre is None else {"label": pre.label, "reason": pre.reason},
        })
    return {
        "readme_path": readme_path,
        "readme_sha256": hashlib.sha256(readme_text.encode()).hexdigest(),
        "steps": rows,
        "image": image,
        "network": network,
        "permissions": [why for _, why in policy.refused] + SANDBOX_RULES,
        "limits": limits.to_dict(),
    }


def fingerprint(packet):
    return hashlib.sha256(json.dumps(packet, sort_keys=True).encode()).hexdigest()


def render(packet, fp):
    L = packet["limits"]
    out = [
        "# Gate: approve, refuse or defer this run",
        "",
        f"**Code to type: `{fp[:8]}`** (fingerprint {fp})",
        "",
        f"- README: `{packet['readme_path']}` (sha256 {packet['readme_sha256'][:16]}…)",
        f"- Docker image: `{packet['image']}`",
        f"- network: `{packet['network']}`",
        f"- limits: {L['max_steps']} steps, {L['max_calls']} Claude calls, {L['max_seconds'] // 60} minutes",
        "- permissions (refused or enforced):",
    ] + [f"  - {p}" for p in packet["permissions"]] + [""] + step_table(packet)
    out += ["", "Approve runs exactly this. Refuse ends without running anything. Defer pauses until you decide.",
            "Any change to the README, commands, dependencies, image, permissions or limits needs a new approval."]
    return "\n".join(out) + "\n"


def step_table(packet):
    out = ["| Order | README line | Command (exact) | Depends on | Preflight |",
           "|---|---|---|---|---|"]
    for s in packet["steps"]:
        cmd = (s["command"] if s["command"] is not None else f"(no command) {s['text']}").replace("|", "\\|")
        dep = "independent" if s["depends_on"] is None and s["independent"] else \
            ("—" if s["depends_on"] is None else f"depends on step {s['depends_on']}")
        pre = "will run" if s["preflight"] is None else f"{s['preflight']['label']}: {s['preflight']['reason']}"
        promised = f" — promises `{s['promised_output']}`" if s["promised_output"] else ""
        out.append(f"| {s['id']} | line {s['readme_line']} | `{cmd}`{promised} | {dep} | {pre} |")
    return out


def record(decision, packet, fp, typed_code, approver, now=None):
    if decision not in CHOICES:
        raise GateError(f"choice must be one of {CHOICES}, got {decision!r}")
    if fingerprint(packet) != fp:
        raise GateError("the packet does not match the fingerprint shown")
    if typed_code != fp[:8]:
        raise GateError("the typed code does not match the code on the screen; nothing recorded")
    return {"decision": decision, "fingerprint": fp, "approver": approver,
            "at": (now or datetime.now(timezone.utc)).isoformat(timespec="seconds"), "used": False}


def check_before_run(approval, packet_now):
    if approval["decision"] == "refuse":
        raise GateError("refused at the gate: nothing will run")
    if approval["decision"] == "defer":
        raise GateError("deferred at the gate: nothing runs until the approver decides")
    if fingerprint(packet_now) != approval["fingerprint"]:
        raise GateError("changed since approval: README, commands, dependencies, image, permissions "
                        "or limits differ from what was approved; the gate must be shown again")
    if approval.get("used"):
        raise GateError("this approval was already used for one run; approve again to run again")


def mark_used(approval):
    approval["used"] = True
    return approval
