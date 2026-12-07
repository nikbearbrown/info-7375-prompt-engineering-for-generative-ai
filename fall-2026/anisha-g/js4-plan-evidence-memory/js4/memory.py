"""The versioned store and the revision rule (PLAN.md §5, v1.1 §10.3).

A writer must say which version it read. Under an exclusive lock on a separate, never-renamed lock file, the store
re-reads the target, compares versions, and either writes version+1 (temp file, fsync, rename) or raises StaleWrite
and writes nothing. Every written version is also kept in versions/<name>.vNNNN.json."""
import fcntl, hashlib, json, os
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path


class StaleWrite(Exception):
    """The version moved between read and write; nothing was written."""


@dataclass
class Snapshot:
    version: int
    data: dict
    sha256: str
    written_at: str = None
    writer: str = None


def now(): return datetime.now().astimezone().isoformat(timespec="seconds")


class Store:
    def __init__(self, path, lock_path=None, versions_dir=None):
        self.path = Path(path)
        self.lock_path = Path(lock_path) if lock_path else self.path.with_name("." + self.path.stem + ".lock")
        self.versions_dir = Path(versions_dir) if versions_dir else self.path.parent / "versions"

    def _read_unlocked(self):
        if not self.path.exists(): return Snapshot(0, {}, hashlib.sha256(b"").hexdigest())
        raw = self.path.read_bytes(); doc = json.loads(raw)
        if not isinstance(doc.get("version"), int) or doc["version"] < 0: raise ValueError(f"{self.path}: bad version")
        return Snapshot(doc["version"], doc["data"], hashlib.sha256(raw).hexdigest(), doc.get("written_at"), doc.get("writer"))

    def read(self):
        return self._read_unlocked()

    def write(self, data, expected_version, writer):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with open(self.lock_path, "a") as lk:                     # the lock file is never renamed or replaced
            fcntl.flock(lk, fcntl.LOCK_EX)
            try:
                cur = self._read_unlocked()                         # re-read the target inside the lock
                if cur.version != expected_version:
                    raise StaleWrite(f"{self.path.name}: expected version {expected_version}, found {cur.version} (written by {cur.writer} at {cur.written_at})")
                new_v = cur.version + 1
                doc = {"version": new_v, "written_at": now(), "writer": writer, "data": data}
                raw = json.dumps(doc, indent=1, ensure_ascii=False, sort_keys=True).encode()
                tmp = self.path.with_name(self.path.name + f".tmp{os.getpid()}")
                with open(tmp, "wb") as f:
                    f.write(raw); f.flush(); os.fsync(f.fileno())
                self.versions_dir.mkdir(parents=True, exist_ok=True)
                (self.versions_dir / f"{self.path.stem}.v{new_v:04d}.json").write_bytes(raw)
                os.replace(tmp, self.path)
                return new_v
            finally:
                fcntl.flock(lk, fcntl.LOCK_UN)
