"""JS4 shared files with a version and a compare-and-swap write (PLAN.md section 0).

Two files use it: the memory state/seen.json and the notes file notes/notes.json. A write names the
version it read. Under an exclusive fcntl.flock on a persistent lock file (tools.locked; PLAN.md
section 8, reopened R2-C5), the current file is re-read; if its version differs, StaleWrite is
raised and nothing is written or merged. Otherwise version + 1 is written by tools.write_file
(temp file and rename). All disk access goes through jobwatch/tools.py and Policy.check().

Written by Claude Code (claude-opus-5-5), 2026-12-06.
"""
import copy
import hashlib
import json

STATE = "state/seen.json"
STATE_LOCK = "state/seen.json.lock"
NOTES = "notes/notes.json"
NOTES_LOCK = "notes/notes.json.lock"


class StaleWrite(Exception):
    """A write based on version `expected` found version `found`: rejected, nothing merged."""

    def __init__(self, path, expected, found, sha_found):
        super().__init__(f"stale write to {path}: expected version {expected}, found {found}; rejected, nothing merged")
        self.path, self.expected, self.found, self.sha_found = path, expected, found, sha_found


class NotVersioned(Exception):
    """The file is absent or carries no integer version (PLAN.md section 4)."""


def sha256(b):
    return hashlib.sha256(b).hexdigest()


def dumps(doc):
    return (json.dumps(doc, ensure_ascii=False, indent=1, sort_keys=True) + "\n").encode("utf-8")


def parse(raw, path):
    try:
        doc = json.loads(raw)
    except ValueError:
        raise NotVersioned(f"{path}: not JSON") from None
    if not isinstance(doc, dict) or type(doc.get("version")) is not int:
        raise NotVersioned(f"{path}: no integer version")
    return doc


def read(tools, path):
    """(doc, raw bytes). Raises NotVersioned when absent or without an integer version."""
    try:
        raw = tools.read_file(path)
    except FileNotFoundError:
        raise NotVersioned(f"{path}: absent (run the init command first)") from None
    return parse(raw, path), raw


def create(tools, path, lock, doc, *, arm=None):
    """One-time init: refuses when the file already exists. Returns the written bytes' sha256."""
    with tools.locked(lock):
        try:
            tools.read_file(path)
        except FileNotFoundError:
            pass
        else:
            raise FileExistsError(f"{path} already exists; init runs once")
        data = dumps(doc)
        if arm:
            tools.policy.arm_state_commit(arm)
        tools.write_file(path, data)
        return sha256(data)


def cas_write(tools, path, lock, expected, build, *, arm=None, on_locked=None):
    """Compare-and-swap. `build(doc_copy)` returns the new document (its version is set here).

    Returns a dict with the versions and sha256 values before and after. Raises StaleWrite when
    the current version is not `expected`. `on_locked` (tests only) runs once the lock is held.
    """
    with tools.locked(lock):
        if on_locked:
            on_locked()
        doc, raw = read(tools, path)
        if doc["version"] != expected:
            raise StaleWrite(path, expected, doc["version"], sha256(raw))
        new = build(copy.deepcopy(doc))
        new["version"] = expected + 1
        data = dumps(new)
        if arm:
            tools.policy.arm_state_commit(arm)
        tools.write_file(path, data)
        return {"version_before": expected, "version_after": expected + 1,
                "sha256_before": sha256(raw), "sha256_after": sha256(data)}
