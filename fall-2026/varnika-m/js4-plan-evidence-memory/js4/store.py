"""The versioned writer of PLAN.md section 6, used for the memory and for the notes.

Every write names the version it read. If the file is still at that version, the write is stored as
version + 1 and a copy goes to the history. If the version has moved, the write is refused (never stored
over the newer version). write_merging() then re-reads, merges its change into the newer version and writes
once more; stale twice means stop.
"""

import fcntl
import json
import os
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path


class Stale(Exception):
    def __init__(self, name, read, found):
        super().__init__("stale write to %s: read v%d, found v%d" % (name, read, found))
        self.read, self.found = read, found


class StaleTwice(Exception):
    pass


def _now():
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds")


def _copy(value):
    return json.loads(json.dumps(value))


class Store:
    def __init__(self, path, name):
        self.path = Path(path)
        self.name = name
        self.history = self.path.parent / "history"
        self.log_path = self.path.parent / ("%s.log.jsonl" % name)

    @contextmanager
    def _locked(self):
        """One writer at a time between the check and the write, even across processes."""
        self.path.parent.mkdir(parents=True, exist_ok=True)
        fd = os.open(str(self.path.parent / (".%s.lock" % self.name)), os.O_CREAT | os.O_RDWR)
        try:
            fcntl.flock(fd, fcntl.LOCK_EX)
            yield
        finally:
            fcntl.flock(fd, fcntl.LOCK_UN)
            os.close(fd)

    def read(self):
        """(version, data). A file that does not exist yet is version 0 with no data."""
        if not self.path.exists():
            return 0, None
        data = json.loads(self.path.read_text(encoding="utf-8"))
        return data["version"], data

    def log(self, entry):
        self.log_path.parent.mkdir(parents=True, exist_ok=True)
        with self.log_path.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(dict(entry, at=_now()), ensure_ascii=False) + "\n")

    def write(self, based_on, data, who, what):
        with self._locked():
            current, _ = self.read()
            if current != based_on:
                self.log({"result": "refused_stale", "file": self.name, "read": based_on, "found": current,
                          "who": who, "what": what})
                raise Stale(self.name, based_on, current)
            stored = dict(_copy(data), version=current + 1)
            text = json.dumps(stored, indent=2, ensure_ascii=False) + "\n"
            tmp = self.path.with_name(self.path.name + ".tmp")
            tmp.write_text(text, encoding="utf-8")
            os.replace(tmp, self.path)
            self.history.mkdir(parents=True, exist_ok=True)
            (self.history / ("%s.v%d.json" % (self.name, current + 1))).write_text(text, encoding="utf-8")
            self.log({"result": "accepted", "file": self.name, "read": based_on, "stored": current + 1,
                      "who": who, "what": what})
            return stored


def write_merging(store, read_version, read_data, change, who, what):
    """Write change(read_data); on a stale write, re-read, apply the change to the newer data, write once more.

    change(data) returns the new data (without its version); it must keep everything it does not own,
    so applying it to the newer version is the merge. Returns (stored, the Stale refusal or None).
    """
    try:
        return store.write(read_version, change(_copy(read_data)), who, what), None
    except Stale as first:
        version, data = store.read()
        try:
            stored = store.write(version, change(_copy(data)), who, what + " (merged after a stale write)")
        except Stale as second:
            store.log({"result": "stopped_stale_twice", "file": store.name, "first": [first.read, first.found],
                       "second": [second.read, second.found], "who": who})
            raise StaleTwice("stale twice: read v%d, found v%d; then read v%d, found v%d; stopped"
                             % (first.read, first.found, second.read, second.found))
        return stored, first


class UncheckedStore(Store):
    """WRONG ON PURPOSE, for the premortem comparison only (PLAN.md section 9): no version check.

    It writes the caller's whole snapshot back as snapshot version + 1, so a stale snapshot overwrites
    what another writer stored in between. Never used by the run.
    """

    def write_snapshot(self, snapshot, who, what):
        stored = dict(_copy(snapshot), version=snapshot["version"] + 1)
        text = json.dumps(stored, indent=2, ensure_ascii=False) + "\n"
        self.path.write_text(text, encoding="utf-8")
        self.history.mkdir(parents=True, exist_ok=True)
        (self.history / ("%s.v%d.unchecked-%s.json" % (self.name, stored["version"], who))).write_text(
            text, encoding="utf-8")
        self.log({"result": "written_without_check", "file": self.name, "snapshot_version": snapshot["version"],
                  "stored": stored["version"], "who": who, "what": what})
        return stored
