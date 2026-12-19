"""The shared notes file both workers write (PLAN.md §7), through the same versioned store as memory.

A note is data with fixed fields only. Text that came from a posting (or from a model reading a posting) may appear
in `reason` or `quote`, always as a JSON string; nothing ever reads those fields as instructions."""
from __future__ import annotations

from typing import Callable

from .store import StaleWrite, Store

SCHEMA = "js4-notes-v1"
FIELDS = {"worker", "key", "verdict", "reason", "quote", "base_version", "run", "at"}
VERDICTS = {"rules": {"keep", "reject", "cannot_tell"}, "claude": {"relevant", "not_relevant", "invalid_output"}}
MAX_REASON, MAX_QUOTE = 400, 300


class BadNote(Exception):
    pass


def validate(note: dict) -> None:
    if set(note) - FIELDS:
        raise BadNote(f"unknown fields {sorted(set(note) - FIELDS)}")
    if note.get("worker") not in VERDICTS:
        raise BadNote(f"unknown worker {note.get('worker')!r}")
    if note.get("verdict") not in VERDICTS[note["worker"]]:
        raise BadNote(f"verdict {note.get('verdict')!r} not allowed for {note['worker']}")
    for f, limit in (("reason", MAX_REASON), ("quote", MAX_QUOTE)):
        v = note.get(f)
        if v is not None and (not isinstance(v, str) or len(v) > limit):
            raise BadNote(f"{f} must be a string of at most {limit} characters")
    if not isinstance(note.get("key"), str) or ":" not in note["key"]:
        raise BadNote("key must be 'board:id'")


def append(store: Store, worker: str, run: str, notes: list[dict], max_attempts: int = 2,
           after_read: Callable[[int], None] | None = None) -> dict:
    """Read-modify-write with the revision rule. A stale write is redone only after a fresh read (so the retry has
    different input), at most once; a second stale write stops (PLAN §4)."""
    for n in notes:
        validate({**n, "worker": worker})
    attempts = []
    for attempt in range(1, max_attempts + 1):
        version, data = store.read()
        if after_read:
            after_read(attempt)                    # the premortem uses this to make both workers read the same version
        merged = list(data.get("notes", [])) + [{**n, "worker": worker, "run": run, "base_version": version}
                                                 for n in notes]
        try:
            new_version = store.write({"schema": SCHEMA, "notes": merged}, version, writer=f"{worker}@{run}")
            attempts.append({"attempt": attempt, "read_version": version, "result": f"accepted as v{new_version}"})
            return {"worker": worker, "accepted": True, "version": new_version, "attempts": attempts}
        except StaleWrite as e:
            attempts.append({"attempt": attempt, "read_version": version, "result": f"rejected: {e}"})
    return {"worker": worker, "accepted": False, "version": None, "attempts": attempts,
            "stopped": "second stale write: stopped, not retried again (PLAN §4)"}


class NaiveStore(Store):
    """DEMONSTRATION ONLY (premortem): the same store without the version check, i.e. last writer wins.
    Never used by the agent; it exists to show the failure the premortem predicted actually happens."""

    def write(self, data: dict, expected_version: int, writer: str) -> int:
        current, _ = self.read()
        import json

        from . import policy
        new = dict(data, version=current + 1, base_version=expected_version, written_by=writer)
        tmp = self.path.with_suffix(".tmp")
        tmp.write_text(json.dumps(new, indent=1, ensure_ascii=False, sort_keys=True) + "\n", encoding="utf-8")
        policy.replace_file(tmp, self.path)
        return current + 1
