"""A versioned JSON document on disk, with optimistic concurrency (Chapter 12), shared by two OS processes.

Chapter 12's teaching Memory is process-local (a threading.Lock). Two watchers are two processes,
so the check-and-write is guarded by a lock FILE created with O_CREAT|O_EXCL (atomic on one filesystem).
The lock is held only for check-and-write, never across a read-think-write cycle: that cycle is what
the expected version protects.

Every accepted write:
  - has version = expected + 1, parent_version = expected, sha256_of_parent = SHA-256 of the parent's bytes;
  - is also kept as state/versions/<name>.vNNNN.json (the versions the brief asks to show).
Every rejected write appends one row to state/rejections.jsonl: who, expected, found, when, why.
"""
from __future__ import annotations

import hashlib
import json
import os
import time
from datetime import datetime, timezone

from . import policy


class StaleWrite(Exception):
    def __init__(self, name, expected, found):
        super().__init__(f"stale write to {name}: expected version {expected}, found {found}")
        self.expected, self.found = expected, found


class Corrupt(Exception):
    pass


def utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%fZ")


def sha256(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


class Store:
    def __init__(self, root, name: str, *, lock_timeout: float = 30.0, check_version: bool = True):
        self.root, self.name = root, name                 # name: "memory" | "notes"
        self.rel = f"state/{name}.json"
        self.lock_timeout = lock_timeout
        self.check_version = check_version                # False = the planted wrong version (last writer wins)

    # ---- read -------------------------------------------------------------------------
    def read(self) -> tuple[dict, bytes]:
        """-> (document, exact bytes). Missing file is an error: version 0 is made only by init()."""
        try:
            raw = policy.read_bytes(self.root, self.rel)
        except FileNotFoundError as e:
            raise Corrupt(f"{self.rel} does not exist; run `js4.py init-state` first") from e
        try:
            doc = json.loads(raw.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError) as e:
            raise Corrupt(f"{self.rel} is not JSON: {e}") from e
        if not isinstance(doc, dict) or type(doc.get("version")) is not int or doc["version"] < 0:
            raise Corrupt(f"{self.rel} has no valid version")
        return doc, raw

    def init(self, body: dict, who: str = "init-state") -> dict:
        path = policy.authorize(self.root, self.rel, "write")
        if path.exists():
            raise Corrupt(f"{self.rel} already exists; refusing to overwrite it with version 0")
        doc = {"version": 0, "parent_version": None, "sha256_of_parent": None, "written_by": who,
               "written_at": utc_now(), "run": None, **body}
        self._put(doc)
        return doc

    # ---- write ------------------------------------------------------------------------
    def write(self, doc_body: dict, *, expected: int, who: str, run: str, note: str = "") -> dict:
        """Accept iff the current version == expected. Returns the new document. Raises StaleWrite."""
        if type(expected) is not int:
            raise TypeError("expected version must be an int")
        with self._lock(who):
            current, raw = self.read()
            self._check_chain(current)
            if self.check_version and current["version"] != expected:
                self._reject(who, run, expected, current["version"], note)
                raise StaleWrite(self.name, expected, current["version"])
            new = {"version": current["version"] + 1, "parent_version": current["version"],
                   "sha256_of_parent": sha256(raw), "written_by": who, "written_at": utc_now(), "run": run,
                   **{k: v for k, v in doc_body.items() if k not in ("version", "parent_version", "sha256_of_parent",
                                                                     "written_by", "written_at", "run")}}
            self._put(new)
            return new

    # ---- internals --------------------------------------------------------------------
    def _check_chain(self, doc):
        """A version file must match its own parent record (PLAN §4: a broken chain is a refusal)."""
        if doc["version"] == 0:
            return
        prev = f"state/versions/{self.name}.v{doc['version'] - 1:04d}.json"
        try:
            parent = policy.read_bytes(self.root, prev)
        except FileNotFoundError as e:
            raise Corrupt(f"parent {prev} is missing") from e
        if sha256(parent) != doc.get("sha256_of_parent"):
            raise Corrupt(f"{self.rel} v{doc['version']}: sha256_of_parent does not match {prev}")

    def _put(self, doc):
        data = (json.dumps(doc, indent=1, ensure_ascii=False, sort_keys=True) + "\n").encode("utf-8")
        policy.write_bytes(self.root, f"state/versions/{self.name}.v{doc['version']:04d}.json", data)
        policy.write_bytes(self.root, self.rel, data)

    def _reject(self, who, run, expected, found, note):
        policy.append_line(self.root, "state/rejections.jsonl", json.dumps(
            {"at": utc_now(), "store": self.name, "writer": who, "run": run, "expected": expected,
             "found": found, "result": "rejected: stale write", "note": note}))

    class _Lock:
        def __init__(self, path, timeout, who):
            self.path, self.timeout, self.who = path, timeout, who

        def __enter__(self):
            t0 = time.monotonic()
            while True:
                try:
                    fd = os.open(self.path, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
                    os.write(fd, f"{self.who} {os.getpid()}\n".encode())
                    os.close(fd)
                    return self
                except FileExistsError:
                    if time.monotonic() - t0 > self.timeout:
                        raise Corrupt(f"lock {self.path} held for more than {self.timeout}s; refusing to break it")
                    time.sleep(0.05)

        def __exit__(self, *exc):
            os.unlink(self.path)

    def _lock(self, who):
        return Store._Lock(policy.authorize(self.root, "state/.lock", "write"), self.lock_timeout, who)
