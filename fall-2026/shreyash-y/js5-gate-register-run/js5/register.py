"""register.json, the control plane (REGISTER.md).

The gate reads every limit from this file at the moment it decides: who may approve, pause and resume,
the one allowed action, the never-list, the allowed hosts, the attention budget, the two time windows
and the retention periods. The values are Shreyash's (inputs/answers-round1*.md); the file format is
Claude Code's design. A proposal records the register's fingerprint, so a register changed after a
proposal was built makes that proposal's yes invalid (js5/gate.py)."""
import json
import pathlib

from js5 import canon

SELF = "js5 (self)"  # the name the agent uses when it pauses itself on a serious violation

REQUIRED = {
    "owner": str, "approvers": list, "may_pause": list, "may_resume": list, "non_human_names": list,
    "allowed_action": str, "never": list, "allowed_hosts": list, "attention_budget": int,
    "review_minutes": int, "proposal_window_hours": int, "approval_life_hours": int, "retention_days": dict,
}


def validate(reg):
    problems = []
    for key, kind in REQUIRED.items():
        if key not in reg:
            problems.append(f"register.json has no {key!r}")
        elif not isinstance(reg[key], kind) or isinstance(reg[key], bool):
            problems.append(f"register.json {key!r} should be a {kind.__name__}")
    if not problems:
        if reg["attention_budget"] < 1 or reg["proposal_window_hours"] < 1 or reg["approval_life_hours"] < 1:
            problems.append("register.json budget and windows must be at least 1")
        if SELF in reg["approvers"] or SELF in reg["may_resume"]:
            problems.append(f"{SELF!r} can never approve or resume")
    return problems


def load(root):
    reg = json.loads((pathlib.Path(root) / "register.json").read_text(encoding="utf-8"))
    problems = validate(reg)
    if problems:
        raise ValueError("; ".join(problems))
    return reg


def fingerprint(reg):
    """The register's fingerprint: canonical JSON, so indentation and key order do not count."""
    return canon.fingerprint(reg)
