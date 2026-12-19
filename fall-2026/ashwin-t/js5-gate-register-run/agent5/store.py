"""A versioned JSON document with a revision rule. Used for both shared memories:

- state/memory.json   seen-postings memory (written only by S7, after approval)
- shared/notes.json   the two watchers' shared notes (written by S2)

Rule (PLAN.md sections 2 and 5): a writer names the revision and hash it read. Under an exclusive,
non-blocking fcntl.flock on a stable lock file, the store rereads the file. If the revision or hash differs,
the write is rejected as stale and nothing changes. Otherwise the new document (revision + 1) is written to a
temporary file, fsynced and atomically renamed over the old one. The lock file is never unlinked. The
operating system releases the lock when its holder exits, even if it is killed. A left-over temporary file is
never authority: readers only ever read the committed file.
"""
from __future__ import annotations

import errno
import fcntl
import json
import os
from contextlib import contextmanager
from pathlib import Path
from typing import Callable, Optional

from .canon import append_jsonl, doc_hash, pretty_bytes, utc_now


class StoreError(RuntimeError):
    """The committed file exists but is unusable. Run-fatal; never restart from revision 0 silently."""


class StaleWrite(RuntimeError):
    def __init__(self, expected_revision, expected_hash, current_revision, current_hash):
        super().__init__(f"stale write: expected revision {expected_revision} ({str(expected_hash)[:12]}), "
                         f"current is {current_revision} ({str(current_hash)[:12]})")
        self.expected_revision = expected_revision
        self.expected_hash = expected_hash
        self.current_revision = current_revision
        self.current_hash = current_hash


class LockBusy(RuntimeError):
    """Another writer holds the lock. Retryable; there is no forced unlock."""


EMPTY_HASH = "none"  # the 'hash' of a store that has no committed file yet (revision 0)


class VersionedStore:
    def __init__(self, path, validate: Callable[[dict], None], events_path=None):
        self.path = Path(path)
        self.lock_path = self.path.with_name(self.path.name + ".lock")
        self.events_path = Path(events_path) if events_path else self.path.with_name(self.path.name + ".events.jsonl")
        self.validate = validate

    # -- reading -------------------------------------------------------------------------------
    def read(self):
        """(doc or None, revision, hash). A missing file is revision 0; a corrupt one raises StoreError."""
        if not self.path.exists():
            return None, 0, EMPTY_HASH
        raw = self.path.read_bytes()
        try:
            doc = json.loads(raw.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise StoreError(f"{self.path} is not valid UTF-8 JSON: {exc}") from None
        try:
            self.validate(doc)
        except (ValueError, TypeError, KeyError) as exc:
            raise StoreError(f"{self.path} failed validation: {exc}") from None
        rev = doc.get("revision")
        if not isinstance(rev, int) or isinstance(rev, bool) or rev < 1:
            raise StoreError(f"{self.path}: revision must be a positive integer")
        return doc, rev, doc_hash(doc)

    # -- writing -------------------------------------------------------------------------------
    @contextmanager
    def locked(self):
        self.lock_path.parent.mkdir(parents=True, exist_ok=True)
        fd = os.open(self.lock_path, os.O_RDWR | os.O_CREAT, 0o644)
        try:
            try:
                fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except OSError as exc:
                if exc.errno in (errno.EWOULDBLOCK, errno.EAGAIN):
                    raise LockBusy(f"{self.lock_path} is held by another writer") from None
                raise
            yield
        finally:
            os.close(fd)  # closing the descriptor releases the flock

    def commit(self, new_doc: dict, expected_revision: int, expected_hash: str, actor: str,
               after_lock: Optional[Callable[[], None]] = None) -> dict:
        """Write new_doc if the committed file is still at expected_revision/expected_hash.

        after_lock is a test hook (called while the lock is held, before the reread); production passes None.
        """
        if new_doc.get("revision") != expected_revision + 1:
            raise StoreError(f"new revision must be {expected_revision + 1}, got {new_doc.get('revision')!r}")
        self.validate(new_doc)
        try:
            with self.locked():
                if after_lock:
                    after_lock()
                _, cur_rev, cur_hash = self.read()
                if (cur_rev, cur_hash) != (expected_revision, expected_hash):
                    event = {"event": "stale-write-rejected", "utc": utc_now(), "actor": actor,
                             "expected_revision": expected_revision, "expected_hash": expected_hash,
                             "current_revision": cur_rev, "current_hash": cur_hash, "file": self.path.name}
                    append_jsonl(self.events_path, event)
                    raise StaleWrite(expected_revision, expected_hash, cur_rev, cur_hash)
                tmp = self.path.with_name(f".{self.path.name}.{os.getpid()}.tmp")
                with open(tmp, "wb") as fh:
                    fh.write(pretty_bytes(new_doc))
                    fh.flush()
                    os.fsync(fh.fileno())
                os.replace(tmp, self.path)
                dfd = os.open(self.path.parent, os.O_RDONLY)
                try:
                    os.fsync(dfd)
                finally:
                    os.close(dfd)
                event = {"event": "committed", "utc": utc_now(), "actor": actor,
                         "from_revision": expected_revision, "from_hash": expected_hash,
                         "revision": new_doc["revision"], "hash": doc_hash(new_doc), "file": self.path.name}
                append_jsonl(self.events_path, event)
                return event
        except LockBusy:
            append_jsonl(self.events_path, {"event": "lock-busy", "utc": utc_now(), "actor": actor,
                                            "expected_revision": expected_revision, "file": self.path.name})
            raise
