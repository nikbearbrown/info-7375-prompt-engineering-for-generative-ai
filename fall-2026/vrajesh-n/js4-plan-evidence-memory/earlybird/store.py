"""A JSON file with a version number and a revision rule (PLAN.md v2 section 7).

The rule: a write says which version it read (`expected`). If the file has moved on, the write is rejected with StaleWrite
and the file is left exactly as it was. Read-compare-write happens under a lock file, so two writers cannot both pass the
compare. A missing file is version 0.
"""
import copy
import json
import os
import time
from pathlib import Path


class StaleWrite(Exception):
    def __init__(self, expected, actual):
        super().__init__(f"stale write rejected: caller read version {expected}, file is at version {actual}")
        self.expected, self.actual = expected, actual


class LockBusy(Exception):
    """A fresh lock file is held by someone else and did not clear in time."""


class Store:
    def __init__(self, path, schema, empty, lock_timeout=60, clock=time.time, lock_wait=5.0):
        self.path, self.schema, self.empty = Path(path), schema, empty
        self.lock_path = Path(str(path) + ".lock")
        self.lock_timeout, self.clock, self.lock_wait = lock_timeout, clock, lock_wait
        self.broken_locks = 0
        self.before_write = None   # test hook: runs after the caller computed its new state, before the write

    # --- lock --------------------------------------------------------
    def _acquire(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        deadline = time.monotonic() + self.lock_wait
        while True:
            try:
                fd = os.open(self.lock_path, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
            except (FileExistsError, PermissionError):   # Windows: PermissionError while the lock is being deleted
                try:
                    held = json.loads(self.lock_path.read_text())
                    age = self.clock() - float(held["time"])
                except (OSError, ValueError, KeyError):
                    age = 0.0
                if age > self.lock_timeout:   # a crashed run left it behind: break it and say so
                    try:
                        os.remove(self.lock_path)
                        self.broken_locks += 1
                    except OSError:
                        pass
                    continue
                if time.monotonic() >= deadline:
                    raise LockBusy(f"{self.lock_path} is held (age {age:.0f}s) and did not clear in {self.lock_wait}s")
                time.sleep(0.005)
                continue
            with os.fdopen(fd, "w") as f:
                json.dump({"pid": os.getpid(), "time": self.clock()}, f)
            return

    def _release(self):
        # On Windows a remove can fail while another thread has the lock file open to read its age; retry, never swallow
        # a failure silently, because a lock that stays behind blocks every later writer until it goes stale.
        for _ in range(200):
            try:
                os.remove(self.lock_path)
                return
            except FileNotFoundError:
                return
            except PermissionError:
                time.sleep(0.005)
        raise LockBusy(f"could not release {self.lock_path}")

    # --- read / write --------------------------------------------------
    def _read_raw(self):
        if not self.path.exists():
            return 0, copy.deepcopy(self.empty)
        doc = json.loads(self.path.read_text(encoding="utf-8"))
        if doc.get("schema") != self.schema or not isinstance(doc.get("version"), int):
            raise ValueError(f"{self.path} is not a {self.schema} file with an integer version")
        return doc["version"], {k: v for k, v in doc.items() if k not in ("schema", "version")}

    def read(self):
        self._acquire()
        try:
            return self._read_raw()
        finally:
            self._release()

    def write(self, expected, data):
        """Write `data` as version expected+1 if the file is still at `expected`. Returns the new version."""
        self._acquire()
        try:
            actual, _ = self._read_raw()
            if actual != expected:
                raise StaleWrite(expected, actual)
            doc = {"schema": self.schema, "version": expected + 1, **data}
            tmp = Path(str(self.path) + ".tmp")
            tmp.write_text(json.dumps(doc, indent=1, ensure_ascii=False), encoding="utf-8")
            for attempt in range(20):   # Windows can briefly refuse to replace a file another process is closing
                try:
                    os.replace(tmp, self.path)
                    break
                except PermissionError:
                    if attempt == 19:
                        raise
                    time.sleep(0.01)
            return expected + 1
        finally:
            self._release()

    def update(self, fn, retries=1):
        """fn(data, version) -> new data, or None for 'nothing to change'. On a stale write: re-read and apply fn again,
        up to `retries` times, then let StaleWrite through."""
        attempts = 0
        while True:
            attempts += 1
            version, data = self.read()
            new = fn(copy.deepcopy(data), version)
            if new is None:
                return {"version": version, "attempts": attempts, "changed": False}
            if self.before_write:
                self.before_write()
            try:
                return {"version": self.write(version, new), "attempts": attempts, "changed": True}
            except StaleWrite:
                if attempts > retries:
                    raise
