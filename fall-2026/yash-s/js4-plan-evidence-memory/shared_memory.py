"""Versioned shared memory with a stable lock file (PLAN.md v1.1, section 7).

One Store is one shared file: memory/postings.json or memory/notes.json. Each has:
  <name>.json        the current version: {"version": k, "written_by", "written_at", ...}
  <name>.v<k>.json   a create-only snapshot of every accepted version (review CE2)
  <name>.lock        the stable lock file, created once and never replaced (review CE1)
  write-log.jsonl    shared, append-only: every accepted and rejected write

The versioned write:
  1. open the stable lock file and take an exclusive flock (with a deadline)
  2. while holding it, re-open <name>.json BY PATH and read its version
  3. if that is not the version this worker read, reject the write as stale and log it
  4. otherwise build version k+1, save its snapshot create-only (fsync), replace the
     current file through a temp file (fsync, os.replace), log it, and release the lock

`lock_target` and `read_for_check` are methods so the CE1 test can plant v1.0's design.
Standard library only (fcntl: POSIX). Nothing here touches the network.
"""
import copy
import datetime
import fcntl
import hashlib
import json
import os
import tempfile
import time
from pathlib import Path


class MemoryError_(Exception):
    """The memory folder cannot be trusted (missing lock, malformed file, missing snapshot)."""


def now_utc():
    return datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%fZ")


def sha256_bytes(b):
    return hashlib.sha256(b).hexdigest()


def dumps(doc):
    return (json.dumps(doc, indent=1, ensure_ascii=False, sort_keys=True) + "\n").encode("utf-8")


def append_log(log_path, record):
    """One os.write on an O_APPEND descriptor per record, then fsync."""
    line = (json.dumps(record, ensure_ascii=False, sort_keys=True) + "\n").encode("utf-8")
    fd = os.open(log_path, os.O_WRONLY | os.O_APPEND | os.O_CREAT, 0o644)
    try:
        os.write(fd, line)
        os.fsync(fd)
    finally:
        os.close(fd)


class Store:
    def __init__(self, folder, name, body_key):
        self.folder = Path(folder)
        self.name = name
        self.body_key = body_key                      # "postings" (a dict) or "notes" (a list)
        self.current = self.folder / f"{name}.json"
        self.lock_path = self.folder / f"{name}.lock"
        self.log_path = self.folder / "write-log.jsonl"
        self.keep_snapshots = True

    def snapshot_path(self, k):
        return self.folder / f"{self.name}.v{k}.json"

    # -- reading -------------------------------------------------------------------
    def read(self):
        """The current version, opened by path. Raises MemoryError_ if malformed."""
        try:
            doc = json.loads(self.current.read_bytes())
        except (OSError, ValueError) as e:
            raise MemoryError_(f"{self.current.name} is unreadable: {e}") from e
        if not isinstance(doc, dict) or type(doc.get("version")) is not int or doc["version"] < 1 \
                or not isinstance(doc.get(self.body_key), dict if self.body_key == "postings" else list):
            raise MemoryError_(f"{self.current.name} is not a valid {self.name} file")
        return doc

    def check(self):
        """S1: the file is valid, its snapshot exists with the same bytes, and the lock file exists."""
        doc = self.read()
        snap = self.snapshot_path(doc["version"])
        if not snap.is_file():
            raise MemoryError_(f"snapshot {snap.name} is missing")
        if sha256_bytes(snap.read_bytes()) != sha256_bytes(self.current.read_bytes()):
            raise MemoryError_(f"{self.current.name} differs from its snapshot {snap.name}")
        if not self.lock_path.is_file():
            raise MemoryError_(f"lock file {self.lock_path.name} is missing")
        return doc, sha256_bytes(self.current.read_bytes())

    # -- the two CE1 points, as methods so a test can plant v1.0's design ---------
    def lock_target(self):
        return self.lock_path            # a stable file that is never replaced

    def read_for_check(self, lock_fd):
        return self.read()               # re-open BY PATH while holding the lock; lock_fd is not read

    # -- writing -------------------------------------------------------------------
    def _acquire(self, fd, deadline):
        while True:
            try:
                fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
                return True
            except BlockingIOError:
                if time.monotonic() >= deadline:
                    return False
                time.sleep(0.02)

    def write(self, expected, build, who, lock_timeout=10.0, hooks=None):
        """One versioned write attempt. Returns a dict; never retries by itself."""
        hooks = hooks or {}
        target = self.lock_target()
        if not Path(target).is_file():
            raise MemoryError_(f"lock target {Path(target).name} is missing")
        fd = os.open(target, os.O_RDONLY)
        try:
            if "before_lock" in hooks:
                hooks["before_lock"]()
            if not self._acquire(fd, time.monotonic() + lock_timeout):
                rec = {"t": now_utc(), "store": self.name, "event": "rejected", "who": who, "expected": expected,
                       "found": None, "reason": f"lock not acquired within {lock_timeout} s"}
                append_log(self.log_path, rec)
                return {"accepted": False, "expected": expected, "found": None, "reason": rec["reason"]}
            current = self.read_for_check(fd)
            found = current["version"]
            if found != expected:
                rec = {"t": now_utc(), "store": self.name, "event": "rejected", "who": who, "expected": expected,
                       "found": found, "reason": "stale write: the version changed since this worker read it"}
                append_log(self.log_path, rec)
                return {"accepted": False, "expected": expected, "found": found, "reason": rec["reason"]}
            new = build(copy.deepcopy(current))
            new["version"] = found + 1
            new["written_by"] = who
            new["written_at"] = now_utc()
            data = dumps(new)
            snap = self.snapshot_path(new["version"])
            if self.keep_snapshots:
                with open(snap, "xb") as f:               # create-only (review CE2)
                    f.write(data)
                    f.flush()
                    os.fsync(f.fileno())
            tmp_fd, tmp = tempfile.mkstemp(dir=self.folder, prefix=f".{self.name}.", suffix=".tmp")
            try:
                with os.fdopen(tmp_fd, "wb") as f:
                    f.write(data)
                    f.flush()
                    os.fsync(f.fileno())
                os.replace(tmp, self.current)
            except BaseException:
                Path(tmp).unlink(missing_ok=True)
                raise
            dfd = os.open(self.folder, os.O_RDONLY)
            try:
                os.fsync(dfd)
            finally:
                os.close(dfd)
            sha = sha256_bytes(data)
            append_log(self.log_path, {"t": now_utc(), "store": self.name, "event": "accepted", "who": who,
                                       "expected": expected, "found": found, "new_version": new["version"],
                                       "snapshot": snap.name if self.keep_snapshots else None, "sha256": sha})
            return {"accepted": True, "expected": expected, "found": found, "new_version": new["version"], "sha256": sha}
        finally:
            try:
                fcntl.flock(fd, fcntl.LOCK_UN)
            finally:
                os.close(fd)

    def write_with_one_rebuild(self, expected, build, who, lock_timeout=10.0):
        """PLAN §5: a stale write is rejected; the worker rebuilds on the version it found
        (the same build function, applied to the new current version) and tries ONCE more.
        Returns (final result, every attempt). A second rejection is 'contention'."""
        attempts = [self.write(expected, build, who, lock_timeout)]
        if not attempts[0]["accepted"] and attempts[0]["found"] is not None:
            attempts.append(self.write(attempts[0]["found"], build, f"{who} (rebuild)", lock_timeout))
        final = dict(attempts[-1])
        if not final["accepted"]:
            final["status"] = "contention" if len(attempts) == 2 else "lock timeout"
        return final, attempts

    # -- creating version 1 (S0 only) ------------------------------------------------
    def create_version_1(self, doc, who):
        """Create-only: refuses if the store already exists."""
        if self.current.exists() or self.snapshot_path(1).exists():
            raise MemoryError_(f"{self.current.name} already exists: version 1 is created only once")
        self.folder.mkdir(parents=True, exist_ok=True)
        with open(self.lock_path, "x"):
            pass
        doc = dict(doc, version=1, written_by=who, written_at=now_utc())
        data = dumps(doc)
        for path in (self.snapshot_path(1), self.current):
            with open(path, "xb") as f:
                f.write(data)
                f.flush()
                os.fsync(f.fileno())
        sha = sha256_bytes(data)
        append_log(self.log_path, {"t": now_utc(), "store": self.name, "event": "accepted", "who": who,
                                   "expected": None, "found": None, "new_version": 1,
                                   "snapshot": self.snapshot_path(1).name, "sha256": sha})
        return sha


def stores(folder):
    return Store(folder, "postings", "postings"), Store(folder, "notes", "notes")


def read_log(folder):
    p = Path(folder) / "write-log.jsonl"
    return [json.loads(x) for x in p.read_text(encoding="utf-8").splitlines() if x.strip()] if p.exists() else []
