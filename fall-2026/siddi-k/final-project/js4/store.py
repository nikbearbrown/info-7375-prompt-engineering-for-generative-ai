"""The revision rule (PLAN.md §6), used by both the memory and the shared notes.

A writer reads (version v, data), works, then calls write(new_data, expected_version=v). Under an exclusive lock
file the store re-reads the version on disk: if it is still v, the write is accepted as v+1 (atomic rename, and an
unchanged copy is kept in versions/); otherwise the write is rejected as stale, nothing changes, and the rejection
is logged. The lock only serialises writers; the version check is what stops a lost update.

An interrupted write (review finding 12; Siddi, D22: "Allow recovery only when the existing snapshot is identical to
the intended snapshot. Otherwise, stop safely and document the recovery procedure"). A write saves versions/vN+1.json
first and installs it second; a crash between the two leaves the snapshot saved and the working file at vN.
  - The next write with the same content (apart from its own written_at and written_by stamp) completes the
    interrupted one: it installs the EXISTING snapshot's bytes, logs a line in <name>.recoveries.jsonl, and returns
    N+1. History is not rewritten.
  - Any other write stops with InterruptedWrite, changes nothing, and logs a rejection.
RECOVERY by hand, when a different write stopped: look at versions/<name>/vN+1.json. If it is the write that was
interrupted, copy it over the working file (a working file may be replaced; no history is deleted or overwritten) and
run again. If it should not be kept, a person decides: the agent never deletes history (D8)."""
from __future__ import annotations

import json
import os
import time
from datetime import datetime, timezone
from pathlib import Path

from . import policy


class StaleWrite(Exception):
    def __init__(self, expected: int, current: int, writer: str):
        super().__init__(f"stale write by {writer}: expected version {expected}, store is at {current}")
        self.expected, self.current, self.writer = expected, current, writer


class LockTimeout(Exception):
    pass


class InterruptedWrite(Exception):
    """A snapshot for the next version exists but was never installed, and this write is different (finding 12)."""


STAMP = ("written_at", "written_by")       # what differs between two writes of the same content


def _content(body: bytes) -> dict:
    return {k: v for k, v in json.loads(body).items() if k not in STAMP}


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds")


class Store:
    def __init__(self, path, lock_timeout: float = 10.0):
        self.path = policy.check_write(path)
        self.versions = self.path.parent / "versions" / self.path.stem
        self.lock = self.path.with_suffix(".lock")
        self.rejections = self.path.parent / f"{self.path.stem}.rejections.jsonl"
        self.lock_timeout = lock_timeout

    def read(self) -> tuple[int, dict]:
        if not self.path.exists():
            return 0, {}
        data = json.loads(self.path.read_text(encoding="utf-8"))
        return int(data["version"]), data

    def _acquire(self):
        deadline = time.monotonic() + self.lock_timeout
        while True:
            try:
                fd = os.open(self.lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
                os.write(fd, f"{os.getpid()} {_now()}".encode())
                os.close(fd)
                return
            except FileExistsError:
                if time.monotonic() > deadline:
                    raise LockTimeout(f"{self.lock} held for more than {self.lock_timeout}s") from None
                time.sleep(0.01)

    def write(self, data: dict, expected_version: int, writer: str) -> int:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._acquire()
        try:
            current, _ = self.read()
            if current != expected_version:
                with open(self.rejections, "a", encoding="utf-8", newline="\n") as f:
                    f.write(json.dumps({"at": _now(), "writer": writer, "expected_version": expected_version,
                                        "store_version": current, "result": "rejected: stale write"}) + "\n")
                raise StaleWrite(expected_version, current, writer)
            new = dict(data, version=current + 1, base_version=current, written_by=writer, written_at=_now())
            body = (json.dumps(new, indent=1, ensure_ascii=False, sort_keys=True) + "\n").encode("utf-8")
            self.versions.mkdir(parents=True, exist_ok=True)
            frozen = self.versions / f"v{current + 1}.json"
            try:
                with open(frozen, "xb") as f:                   # "x": an accepted version is never overwritten
                    f.write(body)
            except FileExistsError:                             # an earlier write stopped before installing it
                existing = frozen.read_bytes()
                try:
                    same = _content(existing) == _content(body)
                except (ValueError, TypeError):
                    same = False
                if not same:
                    why = (f"{frozen.relative_to(self.path.parent).as_posix()} exists but {self.path.name} is at "
                           f"version {current}: an earlier write was interrupted before it was installed, and this "
                           "write is different, so nothing was changed (recovery: js4/store.py docstring)")
                    with open(self.rejections, "a", encoding="utf-8", newline="\n") as f:
                        f.write(json.dumps({"at": _now(), "writer": writer, "expected_version": expected_version,
                                            "store_version": current, "result": "rejected: interrupted earlier write",
                                            "snapshot": frozen.name}) + "\n")
                    raise InterruptedWrite(why) from None
                body = existing                                 # install the snapshot exactly as it was saved
                with open(self.path.parent / f"{self.path.stem}.recoveries.jsonl", "a", encoding="utf-8",
                          newline="\n") as f:
                    f.write(json.dumps({"at": _now(), "writer": writer, "version": current + 1,
                                        "result": "completed an interrupted write with its existing snapshot",
                                        "snapshot": frozen.name}) + "\n")
            tmp = self.path.with_suffix(".tmp")
            tmp.write_bytes(body)
            policy.replace_file(tmp, self.path)       # D8: files are moved or removed only through the policy
            return current + 1
        finally:
            try:
                policy.remove(self.lock)
            except FileNotFoundError:
                pass
