"""Shared memory with a revision rule (PLAN.md section 4).

A memory file is JSON with an integer "version". A writer must say which version it read.
write() takes an exclusive lock, re-reads the file, and only replaces it if the version on disk is
still the one the writer read; otherwise the write is REJECTED. Accepted and rejected writes are
both appended to <name>.log.jsonl, and every accepted version is kept as <name>.v<N>.json.

    snap = read(path)                      # -> {"version": V, "sha256": ..., "data": {...}}
    write(path, snap["version"], new_data, writer="GH", run_id=...)   # -> V+1, or raises StaleWrite

Standard library only (fcntl: macOS / Linux).
"""
import datetime as dt
import fcntl
import hashlib
import json
import os


class StaleWrite(Exception):
    def __init__(self, path, expected, found, writer):
        super().__init__(f"{writer}: read version {expected}, file is at version {found}")
        self.path, self.expected, self.found, self.writer = path, expected, found, writer


def _now():
    return dt.datetime.now(dt.timezone.utc).isoformat(timespec="milliseconds")


def _sha(b):
    return hashlib.sha256(b).hexdigest()


def read(path):
    if not os.path.exists(path):
        return {"version": 0, "sha256": None, "data": None}
    with open(path, "rb") as f:
        raw = f.read()
    doc = json.loads(raw)
    return {"version": doc["version"], "sha256": _sha(raw), "data": doc["data"]}


def _log(path, rec):
    with open(path + ".log.jsonl", "a", encoding="utf-8") as f:
        f.write(json.dumps(rec, ensure_ascii=False) + "\n")


def write(path, expected_version, data, writer, run_id, note=""):
    """Compare-and-swap. Returns the new version; raises StaleWrite if someone wrote first."""
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with open(path + ".lock", "a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)          # read-compare-replace happens under one lock
        try:
            current = read(path)["version"]
            if current != expected_version:
                _log(path, {"at": _now(), "writer": writer, "run_id": run_id, "result": "REJECTED",
                            "read_version": expected_version, "file_version": current, "note": note})
                raise StaleWrite(path, expected_version, current, writer)
            new_version = current + 1
            body = json.dumps({"version": new_version, "written_at": _now(), "written_by": writer,
                               "run_id": run_id, "data": data}, ensure_ascii=False, indent=1).encode()
            tmp = f"{path}.tmp-{os.getpid()}"
            with open(tmp, "wb") as f:
                f.write(body)
                f.flush()
                os.fsync(f.fileno())
            os.replace(tmp, path)                  # atomic on one filesystem: never a half-written file
            stem, ext = os.path.splitext(path)
            with open(f"{stem}.v{new_version}{ext}", "wb") as f:
                f.write(body)
            _log(path, {"at": _now(), "writer": writer, "run_id": run_id, "result": "ACCEPTED",
                        "read_version": expected_version, "new_version": new_version,
                        "sha256": _sha(body), "note": note})
            return new_version
        finally:
            fcntl.flock(lock, fcntl.LOCK_UN)


def update(path, change, writer, run_id, note="", retries=1):
    """Read, apply `change(data) -> data`, write. On a stale write, re-read and re-apply the change
    to the NEW data once (not an identical retry of the same bytes); a second rejection stops."""
    for attempt in range(retries + 1):
        snap = read(path)
        try:
            return write(path, snap["version"], change(snap["data"]), writer, run_id,
                         note=f"{note} attempt {attempt + 1}".strip())
        except StaleWrite:
            if attempt == retries:
                raise
