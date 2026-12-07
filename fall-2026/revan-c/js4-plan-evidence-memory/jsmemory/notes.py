"""PLAN.md §11a notes boundary: one JSON object per LF byte, fixed keys, ASCII only.

Posting text inside `message` is data. Nothing in this module or anywhere in jsmemory interprets a note
as a command; the reader exists to check framing and the state-version sequence.
"""
import json

NOTE_KEYS = ("run_id", "watcher", "state_version", "board_ids", "message")
_TYPES = {"run_id": str, "watcher": str, "state_version": int, "board_ids": list, "message": str}


class NotesInvalid(Exception):
    pass


def _validate(obj, where):
    if not isinstance(obj, dict):
        raise NotesInvalid(f"{where}: not a JSON object")
    if set(obj) != set(NOTE_KEYS):
        raise NotesInvalid(f"{where}: keys {sorted(obj)} are not exactly {sorted(NOTE_KEYS)}")
    for k, t in _TYPES.items():
        if not isinstance(obj[k], t) or (t is int and isinstance(obj[k], bool)):
            raise NotesInvalid(f"{where}: {k} is not {t.__name__}")
    if not all(isinstance(x, str) for x in obj["board_ids"]):
        raise NotesInvalid(f"{where}: board_ids must be strings")
    return obj


def encode_note(note):
    _validate(note, "new note")
    line = json.dumps({k: note[k] for k in NOTE_KEYS}, ensure_ascii=True) + "\n"
    data = line.encode("ascii")
    assert data.count(b"\n") == 1
    return data


def read_notes(path):
    """Frame on the LF byte only (never str.splitlines), and validate every record."""
    try:
        data = path.read_bytes()
    except FileNotFoundError:
        return []
    if not data:
        return []
    if not data.endswith(b"\n"):
        raise NotesInvalid("last record is not terminated by LF (truncated write?)")
    out = []
    for i, line in enumerate(data.split(b"\n")[:-1], start=1):
        try:
            obj = json.loads(line.decode("utf-8"))
        except (UnicodeDecodeError, ValueError) as exc:
            raise NotesInvalid(f"record {i}: not JSON ({exc.__class__.__name__})") from None
        out.append(_validate(obj, f"record {i}"))
    return out


def check_consistency(notes, state_version):
    """None if notes record exactly versions 1..state_version in order; otherwise the problem in words."""
    versions = [n["state_version"] for n in notes]
    expected = list(range(1, state_version + 1))
    if versions != expected:
        return f"note versions {versions} do not match state version {state_version} (expected {expected})"
    return None
