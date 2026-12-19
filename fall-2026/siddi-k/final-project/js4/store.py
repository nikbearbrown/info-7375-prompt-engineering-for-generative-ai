"""The revision rule (PLAN.md §6), used by both the memory and the shared notes.

A writer reads (version v, data), works, then calls write(new_data, expected_version=v). Under an exclusive lock
file the store re-reads the version on disk: if it is still v, the write is accepted as v+1 (atomic rename, and an
unchanged copy is kept in versions/); otherwise the write is rejected as stale, nothing changes, and the rejection
is logged. The lock only serialises writers; the version check is what stops a lost update."""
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
            with open(frozen, "xb") as f:                       # "x": an accepted version is never overwritten
                f.write(body)
            tmp = self.path.with_suffix(".tmp")
            tmp.write_bytes(body)
            policy.replace_file(tmp, self.path)       # D8: files are moved or removed only through the policy
            return current + 1
        finally:
            try:
                policy.remove(self.lock)
            except FileNotFoundError:
                pass
