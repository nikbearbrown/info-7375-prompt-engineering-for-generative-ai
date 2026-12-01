"""Shared worker notes: locked append of JSON lines (PLAN.md sections 4, 7)."""

import fcntl
import json
import os
import pathlib

from agent.formats import check_utc_timestamp, stored_id, to_written_timestamp

REQUIRED_FIELDS = ("worker", "run", "board", "posting_id", "source", "status", "timestamp")
_ALLOWED = set(REQUIRED_FIELDS) | {"data"}


class NoteError(Exception):
    """A note is missing a required field, has an unknown field, or non-string data."""


def _validated(note):
    """Return the note as it will be written, or raise NoteError."""
    if not isinstance(note, dict):
        raise NoteError("a note must be an object")
    missing = [f for f in REQUIRED_FIELDS if f not in note]
    if missing:
        raise NoteError(f"note is missing {', '.join(missing)}")
    unknown = sorted(set(note) - _ALLOWED)
    if unknown:
        raise NoteError(f"unknown note field(s) {', '.join(unknown)}; posting text belongs only in 'data'")
    if "data" in note and not isinstance(note["data"], str):
        raise NoteError("'data' must be a JSON string")
    out = {}
    for field in REQUIRED_FIELDS:
        value = note[field]
        if field == "posting_id":
            try:
                value = stored_id(value)
            except ValueError as exc:
                raise NoteError(str(exc)) from None
        elif not isinstance(value, str) or not value:
            raise NoteError(f"'{field}' must be a non-empty string")
        out[field] = value
    try:
        out["timestamp"] = to_written_timestamp(out["timestamp"])
    except ValueError as exc:
        raise NoteError(str(exc)) from None
    if "data" in note:
        out["data"] = note["data"]
    return out


def append_note(notes_path, note):
    """Append one note as a JSON line under an exclusive lock.

    Allowed keys are REQUIRED_FIELDS plus an optional "data", which must be a
    string; posting text may appear only there. "timestamp" must be ISO 8601
    with a UTC offset; "Z" and "+00:00" are both accepted (PLAN.md v2.3
    section 6). "posting_id" is stored as a string (section 9). Raises
    NoteError otherwise and leaves the file unchanged.
    """
    line = json.dumps(_validated(note), ensure_ascii=False) + "\n"
    with open(pathlib.Path(notes_path), "a", encoding="utf-8") as f:
        fcntl.flock(f.fileno(), fcntl.LOCK_EX)
        try:
            f.write(line)
            f.flush()
            os.fsync(f.fileno())
        finally:
            fcntl.flock(f.fileno(), fcntl.LOCK_UN)


def read_notes(notes_path):
    """Return the notes in file order."""
    path = pathlib.Path(notes_path)
    if not path.exists():
        return []
    notes = []
    with open(path, encoding="utf-8") as f:
        fcntl.flock(f.fileno(), fcntl.LOCK_SH)
        try:
            lines = f.read().splitlines()
        finally:
            fcntl.flock(f.fileno(), fcntl.LOCK_UN)
    for number, line in enumerate(lines, start=1):
        if not line.strip():
            continue
        note = json.loads(line)
        try:
            check_utc_timestamp(note.get("timestamp"))
        except ValueError as exc:
            raise NoteError(f"line {number}: {exc}") from None
        notes.append(note)
    return notes
