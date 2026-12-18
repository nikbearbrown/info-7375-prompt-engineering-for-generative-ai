"""The rules for a human action: who may take it, and the reason it needs. Written by Claude Code, 2026-12-16.

Used by every human action: card decisions and revocations (gate.py) and resuming after a pause
(pause.py). Keeping both rules in one place means those actions can never disagree about them.

  allowed_approvers(root)   CONTRACT C1.1: the names in config/approvers.json. Unreadable -> nobody (fail-closed).
  reason_problem(reason)    CONTRACT C4.2, C4.3, P5:
      reason_missing     nothing, or only spaces
      reason_too_short   fewer than 20 characters after trimming spaces at both ends
      reason_copied      identical (after trimming) to the agent's own reason text
"""
import json
from pathlib import Path

MIN_REASON_CHARS = 20


def allowed_approvers(root):
    """The approver list. Any problem reading it means no one is allowed (fail-closed)."""
    try:
        data = json.loads((Path(root) / "config" / "approvers.json").read_text(encoding="utf-8"))
        names = data["approvers"]
    except (OSError, ValueError, KeyError, TypeError):
        return frozenset()
    if not isinstance(names, list):
        return frozenset()
    return frozenset(n for n in names if isinstance(n, str) and n)


def reason_problem(reason, agent_reasons=()):
    """The reason code for an invalid reason, or None if the reason is valid. Never changes the reason."""
    text = reason.strip() if isinstance(reason, str) else ""
    if not text:
        return "reason_missing"
    if len(text) < MIN_REASON_CHARS:
        return "reason_too_short"
    copies = {r.strip() for r in agent_reasons if isinstance(r, str) and r.strip()}
    joined = "; ".join(r for r in agent_reasons if isinstance(r, str)).strip()
    if joined:
        copies.add(joined)
    if text in copies:
        return "reason_copied"
    return None
