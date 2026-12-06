"""JS4: the shared notes file and its revision rule (PLAN.md section 6).

memory/notes.json holds {"version": N, "doc": {...}}. It is written only through Store.write:
  - a write names the version it was based on
  - inside an exclusive lock (memory/.lock: pid, worker, time), a write whose base is not the current version is rejected as stale
  - otherwise the version goes up by one, the file is replaced atomically (temp file, then rename), a gzipped copy is saved to
    versions/vNNNN.json.gz, and the attempt is appended to writes.jsonl (accepted or rejected)
A lock whose holder process is gone is reported as stale and never broken automatically: only clear_lock(approved_by=...) removes it.
Every remembered fact carries its source: kind (observed | derived | checked), from, at, run, by. Memory never stores a bare "live".
"""
import gzip
import json
import os
import time
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parent.parent
REAL = ROOT / "memory"
KINDS = ("observed", "derived", "checked")
PLAIN = ("board", "provider", "id", "title", "seeded")   # observed text from the source named in "listed"
ET = ZoneInfo("America/New_York")


class StaleWrite(Exception):
    def __init__(self, base, current):
        super().__init__(f"stale write: based on version {base}, current is {current}")
        self.base, self.current = base, current


class Contention(Exception):
    pass


class LockTimeout(Exception):
    def __init__(self, holder):
        super().__init__(f"memory lock held by {holder}")
        self.holder = holder


class StaleLock(Exception):
    def __init__(self, holder):
        super().__init__(f"stale lock: its holder {holder} is no longer running; only an approved clear_lock removes it")
        self.holder = holder


class LockHeld(Exception):
    pass


class RealMemoryRefused(Exception):
    pass


def now():
    return datetime.now(ET).isoformat(timespec="seconds")


def empty():
    return {"schema": "js4-notes-1", "boards": {}, "postings": {}}


def fact(value, kind, from_, at, run, by):
    if kind not in KINDS:
        raise ValueError(f"fact kind must be one of {KINDS}, not {kind!r}")
    if not from_:
        raise ValueError("a fact needs a source ('from')")
    return {"value": value, "kind": kind, "from": from_, "at": at, "run": run, "by": by}


def is_fact(f):
    return isinstance(f, dict) and f.get("kind") in KINDS and bool(f.get("from")) and all(k in f for k in ("at", "run", "by"))


def unsourced(doc):
    """Every remembered value that is not a sourced fact, as 'key field' strings. Empty means every fact has its source."""
    out = []
    for key, p in doc.get("postings", {}).items():
        for field, val in p.items():
            if field in PLAIN:
                continue
            if field == "live":
                out.append(f"{key} live")
            elif isinstance(val, list):
                out += [f"{key} {field}[{i}]" for i, f in enumerate(val) if not is_fact(f)]
            elif isinstance(val, dict) and "kind" in val:
                if not is_fact(val):
                    out.append(f"{key} {field}")
            elif isinstance(val, dict):
                out += [f"{key} {field}.{sub}" for sub, f in val.items() if not is_fact(f)]
            else:
                out.append(f"{key} {field}")
    return out


def _alive(pid):
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    return True


class Store:
    def __init__(self, directory, lock_wait_s=30, revision_rule=True, poll_s=0.05):
        self.d = Path(directory)
        if not revision_rule and self.d.resolve() == REAL.resolve():
            raise RealMemoryRefused("the revision rule can be switched off only on a SEEDED copy, never on memory/")
        self.lock_wait_s, self.revision_rule, self.poll_s = lock_wait_s, revision_rule, poll_s
        self.d.mkdir(parents=True, exist_ok=True)
        (self.d / "versions").mkdir(exist_ok=True)
        self.notes, self.lock, self.log = self.d / "notes.json", self.d / ".lock", self.d / "writes.jsonl"

    def read(self):
        if not self.notes.exists():
            return 0, empty()
        data = json.loads(self.notes.read_text())
        return data["version"], data["doc"]

    def _log(self, entry):
        with open(self.log, "a") as f:
            f.write(json.dumps(dict(entry, at=now()), sort_keys=True) + "\n")

    def _holder(self):
        try:
            return json.loads(self.lock.read_text())
        except (OSError, ValueError):
            return None   # being written right now: treat as held

    def _acquire(self, worker):
        start = time.monotonic()
        while True:
            try:
                fd = os.open(self.lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
            except FileExistsError:
                holder = self._holder()
                if holder and not _alive(int(holder.get("pid", -1))):
                    self._log({"outcome": "stale_lock_refused", "worker": worker, "holder": holder})
                    raise StaleLock(holder)
                if time.monotonic() - start > self.lock_wait_s:
                    raise LockTimeout(holder)
                time.sleep(self.poll_s)
                continue
            with os.fdopen(fd, "w") as f:
                f.write(json.dumps({"pid": os.getpid(), "worker": worker, "at": now()}))
            return

    def _release(self):
        try:
            self.lock.unlink()
        except FileNotFoundError:
            pass

    def write(self, base, worker, doc, note=""):
        self._acquire(worker)
        try:
            current = self.read()[0]
            if self.revision_rule and base != current:
                self._log({"outcome": "rejected_stale", "worker": worker, "base": base, "current": current, "note": note})
                raise StaleWrite(base, current)
            new = current + 1
            data = json.dumps({"version": new, "doc": doc}, sort_keys=True, indent=1)
            tmp = self.d / f".tmp-{os.getpid()}-{new}.json"
            tmp.write_text(data)
            os.replace(tmp, self.notes)
            with open(self.d / "versions" / f"v{new:04d}.json.gz", "xb") as f:
                f.write(gzip.compress(data.encode(), mtime=0))
            self._log({"outcome": "accepted", "worker": worker, "base": base, "current": current, "new": new, "note": note,
                       "revision_rule": self.revision_rule})
            return new
        finally:
            self._release()

    def clear_lock(self, approved_by):
        holder = self._holder()
        if holder and _alive(int(holder.get("pid", -1))):
            raise LockHeld(f"the holder {holder} is still running")
        self._release()
        self._log({"outcome": "lock_cleared", "approved_by": approved_by, "holder": holder})


def update(store, worker, change, rereads=2, before_write=None, note=""):
    """Read, apply change(doc), write. On a stale write, re-read the current version and recompute (not a resend).
    After `rereads` rejections in a row, stop with Contention."""
    rejected = 0
    while True:
        base, doc = store.read()
        change(doc)
        if before_write:
            before_write()
        try:
            return store.write(base, worker, doc, note)
        except StaleWrite:
            rejected += 1
            if rejected > rereads:
                raise Contention(f"{worker}: {rejected} stale writes in a row; stopping")
