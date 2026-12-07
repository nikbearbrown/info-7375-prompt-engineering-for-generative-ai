"""The shared notes (PLAN.md S0, S8): versioned, compare-and-swap writes, a history of every version.

A worker reads the notes (S0) and later writes back a whole new notes file built from the copy it
read plus its own changes. With the version check on (the design), a write whose base version is
no longer current is REJECTED as stale; the worker re-reads, merges its changes by key on top of
the newer version (keeping everyone else's entries), and tries once more. With the check off (a
test-only switch, used only to trigger the premortem), the stale copy silently overwrites.
"""
from __future__ import annotations

import copy
import datetime as dt
import json
import os
from pathlib import Path


class StaleWrite(Exception):
    def __init__(self, base: int, current: int):
        super().__init__(f"stale write: based on version {base}, current is {current}")
        self.base, self.current = base, current


def now() -> str:
    return dt.datetime.now().astimezone().isoformat(timespec="seconds")


class Notes:
    def __init__(self, folder: Path):
        self.folder = Path(folder)
        self.path = self.folder / "notes.json"
        self.history = self.folder / "history.jsonl"

    def read(self) -> dict:
        if not self.path.exists():
            return {"version": 0, "entries": {}, "updated_at": None, "writer": None}
        return json.loads(self.path.read_text())

    def write(self, base: dict, changes: dict, writer: str, check_version: bool = True) -> dict:
        """base: the notes as this writer read them. changes: key -> entry (a full new entry)."""
        current = self.read()
        if check_version and current["version"] != base["version"]:
            raise StaleWrite(base["version"], current["version"])
        new = {"version": base["version"] + 1, "entries": copy.deepcopy(base["entries"]),
               "updated_at": now(), "writer": writer, "parent_version": base["version"]}
        added = [k for k in changes if k not in new["entries"]]
        changed = [k for k in changes if k in new["entries"] and new["entries"][k] != changes[k]]
        new["entries"].update(copy.deepcopy(changes))
        lost = sorted(set(current["entries"]) - set(new["entries"])) if not check_version else []
        self.folder.mkdir(parents=True, exist_ok=True)
        tmp = self.path.with_suffix(".tmp")
        tmp.write_text(json.dumps(new, indent=1, ensure_ascii=False, sort_keys=True) + "\n")
        os.replace(tmp, self.path)                              # atomic on one machine
        with open(self.history, "a") as f:
            f.write(json.dumps({"version": new["version"], "parent": base["version"], "writer": writer,
                                "at": new["updated_at"], "added": len(added), "changed": len(changed),
                                "version_check": check_version, "entries_lost_vs_current": len(lost)}) + "\n")
        return new

    def write_with_retry(self, base: dict, changes: dict, writer: str, trace) -> dict:
        """PLAN.md S8: one write; on a stale rejection, re-read, merge by key, try once more; then refuse."""
        try:
            return {"status": "written", "notes": self.write(base, changes, writer)}
        except StaleWrite as e:
            trace.log("stale-write-rejected", writer=writer, base=e.base, current=e.current)
            fresh = self.read()                                 # re-read: a recomputation, not an identical retry
            try:
                return {"status": "written after merge", "notes": self.write(fresh, changes, writer),
                        "rejected": {"base": e.base, "current": e.current}}
            except StaleWrite as e2:
                trace.log("write-refused", writer=writer, base=e2.base, current=e2.current)
                return {"status": "not written", "rejected": {"base": e2.base, "current": e2.current}}
