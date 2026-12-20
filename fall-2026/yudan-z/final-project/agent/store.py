"""Versioned shared files (PLAN §3, S5 and S8): runs/state/memory.json and runs/state/notes.json.

A writer names the version it read (base). The write takes a lock by exclusive create, re-reads the version
INSIDE the lock, and is rejected as stale if the version moved. Data from postings is stored as JSON strings
and never interpreted.

Test hook (PLAN §4): JS4_BUMP_VERSION=<name> makes every write to that store find the version moved, as if
another writer got there first, so the stale path can be triggered on purpose.
"""
import json
import os
import time


class StaleWrite(Exception):
    def __init__(self, path, base, current):
        super().__init__(f"stale-write rejected: {os.path.basename(path)} is at version {current}, "
                         f"the write was based on version {base}")
        self.base, self.current = base, current


class MissingStore(Exception):
    pass


class VersionedStore:
    def __init__(self, path, name, log=None, lock_wait=10.0, history=True):
        self.path, self.name, self.log = path, name, log if log is not None else []
        self.history = history
        self.lock = path + ".lock"
        self.lock_wait = lock_wait

    def read(self, first_run=False):
        if not os.path.exists(self.path):
            if first_run:
                return 0, {}
            raise MissingStore(f"{self.name} missing at {self.path} (use --first-run only for the very first run)")
        with open(self.path, encoding="utf-8") as fh:
            doc = json.load(fh)
        return doc["version"], doc["data"]

    def _acquire(self):
        deadline = time.monotonic() + self.lock_wait
        while True:
            try:
                fd = os.open(self.lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
                os.write(fd, str(os.getpid()).encode())
                os.close(fd)
                return
            except FileExistsError:
                if time.monotonic() > deadline:
                    raise TimeoutError(f"lock {self.lock} held for more than {self.lock_wait}s")
                time.sleep(0.05)

    def _release(self):
        try:
            os.remove(self.lock)
        except FileNotFoundError:
            pass

    def _current_version(self):
        if not os.path.exists(self.path):
            return 0
        with open(self.path, encoding="utf-8") as fh:
            return json.load(fh)["version"]

    def write(self, data, base, writer):
        os.makedirs(os.path.dirname(self.path), exist_ok=True)
        self._acquire()
        try:
            current = self._current_version()
            if os.environ.get("JS4_BUMP_VERSION") == self.name:
                current += 1  # test hook: pretend another writer committed between our read and this write
            if current != base:
                self.log.append({"store": self.name, "writer": writer, "event": "stale-write rejected",
                                 "base": base, "current": current})
                raise StaleWrite(self.path, base, current)
            new = base + 1
            tmp = self.path + f".tmp{os.getpid()}"
            with open(tmp, "w", encoding="utf-8") as fh:
                json.dump({"version": new, "written_by": writer, "data": data}, fh, ensure_ascii=False, indent=1)
            os.replace(tmp, self.path)
            if self.history:  # every version is kept, so the day-1 / day-2 diff can be shown
                hist = os.path.join(os.path.dirname(self.path), "history")
                os.makedirs(hist, exist_ok=True)
                with open(self.path, "rb") as src, open(os.path.join(hist, f"{self.name}-v{new}.json"), "wb") as dst:
                    dst.write(src.read())
            self.log.append({"store": self.name, "writer": writer, "event": "write", "base": base, "new": new})
            return new
        finally:
            self._release()

    def update(self, writer, change, retries=1):
        """Read, apply change(data) -> data, write. On a stale write: re-read and apply the change again on
        the new base, at most `retries` times; then give up (PLAN §4)."""
        for attempt in range(retries + 1):
            base, data = self.read()
            try:
                return self.write(change(data), base, writer)
            except StaleWrite:
                if attempt == retries:
                    raise
