"""Versioned shared memory with a revision rule (PLAN.md section 7).

One JSON document per store (`state/seen.json`, `notes/notes.json`):

    {"version": 3, "written_by": "...", "written_at": "...", "data": {...}}

Revision rule (compare-and-swap): a writer passes the version it read. Under a
lock file, the store re-reads the current version; if it is not the version the
writer read, the write is rejected with StaleWrite and logged in
`<dir>/rejections.jsonl`. An accepted write gets version + 1 and an immutable
copy in `<dir>/history/<name>-v000N.json`.

`write_unchecked` skips the version check. It exists only so the premortem can
show the lost update that compare-and-swap prevents; no agent step calls it.
"""

from __future__ import annotations

import json
import os
import time
from datetime import datetime, timezone
from pathlib import Path


def now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


class StaleWrite(Exception):
    def __init__(self, store: str, writer: str, expected: int, actual, why: str):
        self.store, self.writer, self.expected, self.actual, self.why = store, writer, expected, actual, why
        super().__init__(f"stale write to {store} by {writer}: read v{expected}, stored is {actual} ({why})")


def fact(value, source: str, observed_at: str) -> dict:
    """A remembered fact always says where it came from and when."""
    if not source:
        raise ValueError("a remembered fact needs a source")
    if not observed_at:
        raise ValueError("a remembered fact needs observed_at")
    return {"value": value, "source": source, "observed_at": observed_at}


def check_sources(postings: dict) -> list[str]:
    """Names of facts ('uid.field') that lack a source or observed_at."""
    bad = []
    for uid, rec in postings.items():
        for field, f in rec.items():
            if isinstance(f, dict) and "value" in f and not (f.get("source") and f.get("observed_at")):
                bad.append(f"{uid}.{field}")
    return bad


class Store:
    def __init__(self, directory: Path | str, name: str, guard=None):
        self.dir = Path(directory)
        self.name = name
        self.path = self.dir / f"{name}.json"
        self.lock = self.dir / f"{name}.lock"
        self.hist = self.dir / "history"
        self.rej = self.dir / "rejections.jsonl"
        # guard(path) is called before every write (the agent passes Policy.check_write).
        self.guard = guard or (lambda p: p)

    # ---- reading -------------------------------------------------------

    def read(self) -> tuple[int, dict]:
        if not self.path.exists():
            return 0, {}
        doc = json.loads(self.path.read_text(encoding="utf-8"))
        return int(doc["version"]), doc["data"]

    def history_count(self) -> int:
        return len(list(self.hist.glob(f"{self.name}-v*.json"))) if self.hist.exists() else 0

    # ---- writing -------------------------------------------------------

    def _acquire(self, wait: float) -> bool:
        deadline = time.monotonic() + wait
        while True:
            try:
                fd = os.open(self.lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
                os.write(fd, f"{os.getpid()} {now()}".encode())
                os.close(fd)
                return True
            except FileExistsError:
                if time.monotonic() >= deadline:
                    return False
                time.sleep(0.05)

    def _reject(self, writer: str, expected: int, actual, why: str):
        self.guard(self.rej)
        with self.rej.open("a", encoding="utf-8") as f:
            f.write(json.dumps({"at": now(), "store": self.name, "writer": writer,
                                "expected": expected, "actual": actual, "why": why}) + "\n")
        raise StaleWrite(self.name, writer, expected, actual, why)

    def _commit(self, data: dict, version: int, writer: str, note: str = "") -> int:
        doc = {"version": version, "written_by": writer, "written_at": now(), "note": note, "data": data}
        text = json.dumps(doc, indent=2, sort_keys=True) + "\n"
        self.hist.mkdir(parents=True, exist_ok=True)
        hist_file = self.guard(self.hist / f"{self.name}-v{version:04d}.json")
        if Path(hist_file).exists():
            raise RuntimeError(f"history file {hist_file} already exists; refusing to overwrite")
        Path(hist_file).write_text(text, encoding="utf-8")
        tmp = self.guard(self.dir / f".{self.name}.tmp")
        Path(tmp).write_text(text, encoding="utf-8")
        os.replace(tmp, self.guard(self.path))       # atomic on one filesystem
        return version

    def write(self, data: dict, expected_version: int, writer: str, note: str = "",
              lock_wait: float = 2.0) -> int:
        self.dir.mkdir(parents=True, exist_ok=True)
        if not self._acquire(lock_wait):
            self._reject(writer, expected_version, "locked", "lock held by another writer")
        try:
            actual, _ = self.read()
            if actual != expected_version:
                self._reject(writer, expected_version, actual, "version changed since read")
            return self._commit(data, actual + 1, writer, note)
        finally:
            try:
                os.remove(self.lock)
            except FileNotFoundError:
                pass

    def write_unchecked(self, data: dict, writer: str, note: str = "premortem: no version check") -> int:
        """Test/premortem only: last writer wins. Never called by agent steps."""
        self.dir.mkdir(parents=True, exist_ok=True)
        actual, _ = self.read()
        return self._commit(data, actual + 1, writer, note)
