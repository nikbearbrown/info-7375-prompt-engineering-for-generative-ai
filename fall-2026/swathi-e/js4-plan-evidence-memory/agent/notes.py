"""Shared worker notes: locked append of JSON lines (PLAN.md sections 4, 7)."""

REQUIRED_FIELDS = ("worker", "run", "board", "posting_id", "source", "status", "timestamp")


class NoteError(Exception):
    """A note is missing a required field, has an unknown field, or non-string data."""


def append_note(notes_path, note):
    """Append one note as a JSON line under an exclusive lock.

    Allowed keys are REQUIRED_FIELDS plus an optional "data", which must be a
    string; posting text may appear only there. "timestamp" must be ISO 8601
    with a UTC offset; "Z" and "+00:00" are both accepted (PLAN.md v2.3
    section 6). "posting_id" is stored as a string (section 9). Raises
    NoteError otherwise and leaves the file unchanged.
    """
    raise NotImplementedError


def read_notes(notes_path):
    """Return the notes in file order."""
    raise NotImplementedError
