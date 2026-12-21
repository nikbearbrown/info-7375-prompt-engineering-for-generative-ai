"""State: the postings read and the model calls per day (DESIGN.md 5.7; Phase 2 plan, Task 8).

  state/fineprint.json
  {"schema": "fineprint-state/1", "revision": n,
   "read": {"<board> <key> <split>": {"board", "key", "split", "run_id", "text_sha256", "result_path"}},
   "calls": {"YYYY-MM-DD": n}}

- read: each posting a live run has read, per split, with the run that read it and where its
  result is. A resumed run skips a posting read already, and its result stands (DESIGN 5.9).
- calls: the model calls made on each day (UTC), for the day cap (150 by default, fineprint/run.py),
  because Claude Code's usage limits apply to the student's login.

One revision number and a compare-before-write check (JS4's lost-update lesson): save() refuses
with StateConflict when the file's revision is no longer the one loaded, so two runs cannot
overwrite each other's counts. A missing file is empty, at revision 0. A damaged file raises
jobwatch.errors.StateError and is never reset: a person fixes it or moves it aside. A save writes
a temporary file next to the state and renames it, so the file is whole or unchanged.

The shortlist is not here: it is the gate's own file, shortlist/shortlist.json (fineprint/gate.py),
as INTERFACE.md says. That is a change from DESIGN 5.7, which had it in this file."""

import datetime as dt
import json
import os
import re
import tempfile
from pathlib import Path

from jobwatch.errors import StateError

SCHEMA = "fineprint-state/1"
SPLITS = ("held-out", "development")
_DAY = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}")
ENTRY_KEYS = ("board", "key", "split", "run_id", "text_sha256", "result_path")


class StateConflict(Exception):
    """The state file changed after it was loaded; nothing was written."""


def _check_day(day):
    if not isinstance(day, str) or not _DAY.fullmatch(day):
        raise ValueError(f"a day is YYYY-MM-DD, not {day!r}")
    try:
        dt.date.fromisoformat(day)
    except ValueError:
        raise ValueError(f"{day!r} is not a date") from None
    return day


def _whole(n):
    return type(n) is int and n >= 0


def _damaged(path, why):
    return StateError(f"{path} is damaged ({why}); it is never reset: fix it or move it aside")


def _read(path):
    """The file's document, or None when there is no file. Raises StateError when it is damaged."""
    try:
        text = Path(path).read_text(encoding="utf-8")
    except FileNotFoundError:
        return None
    try:
        document = json.loads(text)
    except ValueError as error:
        raise _damaged(path, f"not JSON: {error}") from None
    if not isinstance(document, dict) or document.get("schema") != SCHEMA:
        raise _damaged(path, f"not a {SCHEMA} document")
    if not _whole(document.get("revision")):
        raise _damaged(path, "the revision is not a whole number")
    read, calls = document.get("read"), document.get("calls")
    if not isinstance(read, dict) or not all(isinstance(entry, dict) for entry in read.values()):
        raise _damaged(path, "read is not an object of entries")
    if not isinstance(calls, dict):
        raise _damaged(path, "calls is not an object")
    for day, n in calls.items():
        try:
            _check_day(day)
        except ValueError:
            raise _damaged(path, f"calls has a key that is not a day: {day!r}") from None
        if not _whole(n):
            raise _damaged(path, f"calls on {day} is not a whole number")
    return document


class State:
    def __init__(self, path, document):
        self.path = Path(path)
        self._loaded = None if document is None else document["revision"]
        self.revision = 0 if document is None else document["revision"]
        self._read = {} if document is None else {k: dict(v) for k, v in document["read"].items()}
        self._calls = {} if document is None else dict(document["calls"])

    @classmethod
    def load(cls, path):
        return cls(path, _read(path))

    # Postings read -----------------------------------------------------------------------------

    @staticmethod
    def _key(board, key, split):
        return f"{board} {key} {split}"

    def result_for(self, board, key, split):
        entry = self._read.get(self._key(board, key, split))
        return None if entry is None else dict(entry)

    def mark_read(self, board, key, *, split, run_id, text_sha256, result_path):
        if split not in SPLITS:
            raise ValueError(f"split must be one of {', '.join(SPLITS)}, not {split!r}")
        for name, value in (("board", board), ("key", key), ("run_id", run_id), ("result_path", result_path)):
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{name} must be non-empty text, not {value!r}")
        self._read[self._key(board, key, split)] = {"board": board, "key": key, "split": split, "run_id": run_id,
                                                    "text_sha256": text_sha256, "result_path": result_path}

    # Calls per day -----------------------------------------------------------------------------

    def calls_on(self, day):
        return self._calls.get(_check_day(day), 0)

    def add_calls(self, day, n):
        _check_day(day)
        if not _whole(n):
            raise ValueError(f"a number of calls is a whole number from 0, not {n!r}")
        self._calls[day] = self._calls.get(day, 0) + n

    # Saving ------------------------------------------------------------------------------------

    def save(self):
        """Write the state as revision + 1, or raise StateConflict if the file changed since load."""
        current = _read(self.path)
        now = None if current is None else current["revision"]
        if now != self._loaded:
            was = "no file" if self._loaded is None else f"revision {self._loaded}"
            found = "no file" if now is None else f"revision {now}"
            raise StateConflict(f"{self.path.name} changed since it was loaded ({was}, now {found}); "
                                f"nothing was written")
        revision = self.revision + 1
        document = {"schema": SCHEMA, "revision": revision, "read": dict(sorted(self._read.items())),
                    "calls": dict(sorted(self._calls.items()))}
        self.path.parent.mkdir(parents=True, exist_ok=True)
        handle, temp = tempfile.mkstemp(dir=self.path.parent, prefix=f".{self.path.name}.", suffix=".partial")
        try:
            with os.fdopen(handle, "w", encoding="utf-8") as out:
                out.write(json.dumps(document, indent=2, ensure_ascii=False) + "\n")
            os.replace(temp, self.path)
        except BaseException:
            if os.path.exists(temp):
                os.remove(temp)
            raise
        self.revision = self._loaded = revision
