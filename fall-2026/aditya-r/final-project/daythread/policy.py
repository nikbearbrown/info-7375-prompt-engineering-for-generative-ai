"""The v0.5 action policy (INTERFACE.md section 4): allowlisted target and exact payload schema.

Aditya, 2026-12-17: "Reject external destinations in the target or payload, including attempts to
route through extra fields." The checks below are Claude's specification of that decision,
implemented by Claude (Opus 5.5) on 2026-12-18. Pure functions; no I/O.
"""

from __future__ import annotations

import re
from datetime import date

ALLOWED_TARGETS = ("internal:care-team-queue",)
ALLOWED_ACTION_TYPES = ("schedule_follow_up",)
PAYLOAD_KEYS = ("client_id", "concern_type", "observation_ids", "due_day", "message")
CONCERN_TYPES = ("fall", "medication", "confusion", "not_eating")

_DAY = re.compile(r"\d{4}-\d{2}-\d{2}")
_PHONE = re.compile(r"\d(?:[\s\-.()+]*\d){6,}")
_BANNED = ("@", "://", "www.")
_BANNED_CI = ("http", "mailto:", "sms:", "tel:")


def target_allowed(target) -> bool:
    return isinstance(target, str) and target in ALLOWED_TARGETS


def message_problem(message) -> str | None:
    if not isinstance(message, str):
        return "message_not_str"
    stripped = message.strip()
    if not 1 <= len(stripped) <= 280:
        return "message_length"
    if "\n" in message or "\r" in message:
        return "message_lines"
    if any(b in message for b in _BANNED) or any(b in message.casefold() for b in _BANNED_CI):
        return "message_destination"
    if _PHONE.search(_DAY.sub(" ", message)):
        return "message_number"
    return None


def payload_problem(payload, *, client_id: str, day: str, active_observations: set[str]) -> str | None:
    """None when the payload satisfies the exact schema, else a short reason (for the audit log)."""
    if not isinstance(payload, dict):
        return "payload_not_dict"
    if set(payload) != set(PAYLOAD_KEYS):
        return "payload_keys"
    if not isinstance(payload["client_id"], str) or payload["client_id"] != client_id:
        return "client_id"
    if not isinstance(payload["concern_type"], str) or payload["concern_type"] not in CONCERN_TYPES:
        return "concern_type"
    obs = payload["observation_ids"]
    if (not isinstance(obs, list) or not obs or not all(isinstance(o, str) for o in obs)
            or len(set(obs)) != len(obs) or not set(obs) <= active_observations):
        return "observation_ids"
    due = payload["due_day"]
    if not isinstance(due, str) or not _DAY.fullmatch(due):
        return "due_day_format"
    try:
        if date.fromisoformat(due) < date.fromisoformat(day):
            return "due_day_before_day"
    except ValueError:
        return "due_day_invalid"
    return message_problem(payload["message"])


def action_problem(action, *, client_id: str, day: str, active_observations: set[str]) -> str | None:
    """Re-validation of a stored action at execution: 'target_not_allowed' or 'payload_not_allowed'."""
    if not isinstance(action, dict) or action.get("type") not in ALLOWED_ACTION_TYPES:
        return "payload_not_allowed"
    if not target_allowed(action.get("target")):
        return "target_not_allowed"
    if payload_problem(action.get("payload"), client_id=client_id, day=day,
                       active_observations=active_observations):
        return "payload_not_allowed"
    return None
