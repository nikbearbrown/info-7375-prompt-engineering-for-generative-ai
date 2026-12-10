"""A versioned JSON file with the write protocol from PLAN.md section 7 (review criticism C1).

Used for both shared memories: out/memory/state.json (coordinator) and out/notes/notes.json (workers).

A document is {"version": N, "based_on": N-1, "written_by", "written_at", "data": {...}}.
Every version is also kept as <name>.v<N>.json, so the history can be shown.

Write protocol:
  1. create <file>.lock with exclusive create (O_CREAT | O_EXCL), recording who and when;
     if it exists, wait up to LOCK_WAIT seconds, then refuse (LockBusy); a lock older than
     LOCK_STALE seconds is reported, never broken automatically;
  2. under the lock, re-read the file's version; if it is not the version this write was based
     on, refuse (StaleWrite) and write nothing;
  3. write the new document to a temp file, then atomically rename it over the target (os.replace);
  4. delete the lock.
A version check done without the lock (check-then-write) is the wrong version this replaces:
see tests/wrong_versions.py and experiments/premortem.py.
"""
import hashlib
import json
import os
import tempfile
import time
from datetime import datetime, timezone
from pathlib import Path

from agent4 import policy

LOCK_WAIT = 5.0
LOCK_STALE = 60.0


class StaleWrite(Exception):
    """The file moved on since this write's base version was read. Nothing was written."""

    def __init__(self, path, based_on, on_disk):
        super().__init__(f"stale write refused: {Path(path).name} is at version {on_disk}, "
                         f"this write was based on version {based_on}")
        self.based_on, self.on_disk = based_on, on_disk


class LockBusy(Exception):
    """Another writer holds the lock. Nothing was written."""


def now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds")


def sha256_file(path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def read(path) -> dict:
    """Return {"doc", "version", "sha256"}; a missing file is version 0 with no doc."""
    p = Path(path)
    if not p.exists():
        return {"doc": None, "version": 0, "sha256": None}
    raw = p.read_bytes()
    doc = json.loads(raw)
    return {"doc": doc, "version": doc["version"], "sha256": hashlib.sha256(raw).hexdigest()}


def _lock(path, who: str, wait: float):
    lock = Path(str(path) + ".lock")
    deadline = time.monotonic() + wait
    while True:
        try:
            fd = os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
        except FileExistsError:
            if time.monotonic() >= deadline:
                try:
                    holder = json.loads(lock.read_text(encoding="utf-8"))
                except (OSError, ValueError):
                    holder = {"who": "?", "at": "?"}
                age = time.time() - lock.stat().st_mtime if lock.exists() else 0
                note = " (older than 60 s: reported, not broken)" if age > LOCK_STALE else ""
                raise LockBusy(f"lock on {Path(path).name} held by {holder.get('who')} since "
                               f"{holder.get('at')}{note}")
            time.sleep(0.05)
            continue
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump({"who": who, "pid": os.getpid(), "at": now()}, f)
        return lock


def write(path, data: dict, based_on: int, who: str, wait: float = LOCK_WAIT, after_lock=None) -> dict:
    """Write `data` as version based_on + 1, through the protocol. Returns the new {"version", "sha256"}.

    after_lock: test hook, called while the lock is held, before the re-read (to force interleavings).
    """
    path = policy.check_write(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    lock = _lock(path, who, wait)
    try:
        if after_lock:
            after_lock()
        on_disk = read(path)["version"]
        if on_disk != based_on:
            raise StaleWrite(path, based_on, on_disk)
        doc = {"version": based_on + 1, "based_on": based_on, "written_by": who, "written_at": now(),
               "data": data}
        body = (json.dumps(doc, indent=1, ensure_ascii=False, sort_keys=True) + "\n").encode("utf-8")
        fd, tmp = tempfile.mkstemp(dir=path.parent, prefix=f".{path.stem}.", suffix=".tmp")
        with os.fdopen(fd, "wb") as f:
            f.write(body)
        os.replace(tmp, path)
        history = policy.check_write(path.with_name(f"{path.stem}.v{doc['version']}{path.suffix}"))
        history.write_bytes(body)
        return {"version": doc["version"], "sha256": hashlib.sha256(body).hexdigest()}
    finally:
        try:
            os.unlink(lock)
        except FileNotFoundError:
            pass


def update(path, change, who: str, attempts: int = 3, wait: float = LOCK_WAIT, log=None) -> dict:
    """Read, apply change(data) -> new data, write. On StaleWrite, re-read and re-apply the change
    on top of the newer version (a new write, not a resend of the same bytes), at most `attempts` times."""
    for i in range(attempts):
        cur = read(path)
        data = change(json.loads(json.dumps((cur["doc"] or {}).get("data", {}))))
        try:
            return write(path, data, cur["version"], who, wait)
        except StaleWrite as e:
            if log:
                log({"event": "stale_write_refused", "who": who, "based_on": e.based_on, "on_disk": e.on_disk,
                     "attempt": i + 1, "next": "re-read and re-apply" if i + 1 < attempts else "give up"})
    raise StaleWrite(path, -1, read(path)["version"])
