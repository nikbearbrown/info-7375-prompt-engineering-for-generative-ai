"""Versioned JSON store with stale-write rejection (PLAN.md section 7).

    v, data = s.read()
    s.write(new_data, expected_version=v, writer="...")   # -> v + 1, or StaleWrite

Revision rule:
- `version` is an integer owned by the store, incremented on every successful
  write. A caller cannot set it.
- A write whose expected_version is not the file's current version is
  REJECTED (StaleWrite). The file is not touched; nothing is merged.
- Read, compare and replace happen inside ONE exclusive fcntl.flock on
  state/.<name>.lock (PLAN.md R2). Without it, two processes can both pass
  the compare and the second replace silently wins.
- Every write and every rejection is appended to logs/store_events.jsonl.
- Every successful version is also saved as logs/<stem>_history/v<N>.json,
  so two versions can be diffed later (the live file holds only the latest).
- An unreadable file is StoreCorrupt, never "version 0".

All writes go through JS4's WritePolicy (JS2's, extended to these stores).
"""
import fcntl
import json
import os
from datetime import datetime, timezone


class StaleWrite(Exception):
    def __init__(self, path, expected, actual, writer):
        super().__init__(f"stale write to {path.name} by {writer!r}: expected version {expected}, file is at {actual}")
        self.expected, self.actual, self.writer = expected, actual, writer


class StoreCorrupt(Exception):
    pass


def _now():
    return datetime.now(timezone.utc).isoformat(timespec="microseconds")


class VersionedStore:
    def __init__(self, path, policy, _between_compare_and_replace=None):
        self.path, self.policy = path, policy
        self.lock_path = path.with_name(f".{path.name}.lock")
        self.events_path = policy.root / "logs" / "store_events.jsonl"
        self.history_dir = policy.root / "logs" / f"{path.stem}_history"
        self._hook = _between_compare_and_replace  # tests only

    def _load(self):
        if not self.path.exists():
            return 0, None
        try:
            data = json.loads(self.path.read_text())
            v = data["version"]
            if not isinstance(v, int) or v < 1:
                raise ValueError(f"bad version {v!r}")
            return v, data
        except (OSError, ValueError, KeyError, TypeError) as e:
            raise StoreCorrupt(f"{self.path} is unreadable: {type(e).__name__}: {e}") from e

    def read(self):
        return self._load()

    def _event(self, **e):
        self.policy.check_write(self.events_path)
        with open(self.events_path, "a") as f:
            f.write(json.dumps({"at": _now(), "store": self.path.name, "pid": os.getpid(), **e}) + "\n")

    def write(self, data, expected_version, writer):
        self.policy.check_write(self.lock_path)
        fd = os.open(self.lock_path, os.O_RDWR | os.O_CREAT | os.O_NOFOLLOW, 0o644)
        try:
            fcntl.flock(fd, fcntl.LOCK_EX)
            actual, _ = self._load()
            if actual != expected_version:
                self._event(event="stale_write_rejected", writer=writer, expected=expected_version, actual=actual)
                raise StaleWrite(self.path, expected_version, actual, writer)
            if self._hook:
                self._hook()
            new = {**data, "version": actual + 1, "written_at": _now(), "written_by": writer}
            blob = (json.dumps(new, indent=1, ensure_ascii=False, default=str) + "\n").encode()
            self.policy.write_bytes(self.path, blob)
            self.policy.write_bytes(self.history_dir / f"v{actual + 1}.json", blob)
            self._event(event="write", writer=writer, version=actual + 1)
            return actual + 1
        finally:
            fcntl.flock(fd, fcntl.LOCK_UN)
            os.close(fd)
