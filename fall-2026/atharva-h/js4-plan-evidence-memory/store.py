"""The versioned store behind shared memory (state/memory.json) and the shared notes (state/notes.json).

PLAN.md "Memory": a write states the revision it read. Under an exclusive file lock, the current
revision is read again; if it differs, the write is REJECTED and logged. Otherwise the new content is
written to a temporary file and moved into place with os.replace (atomic on one filesystem), and the
revision goes up by one. The version check and the write happen inside the same lock, so two writers
can never both pass the check against the same revision.

Every commit and every rejection is appended to state/store_log.jsonl and to the run's trace.
v1.3: every committed revision's full content is also kept, compressed, as
state/history/<file>.r<N>.json.gz. It is written once, with "x" mode, and never overwritten.
The store never interprets the content it stores: notes text is data, never instructions.
"""
import datetime as dt
import fcntl
import gzip
import json
import os

from policy import PolicyViolation


class StaleWrite(Exception):
    def __init__(self, path, based_on, current, writer):
        super().__init__(f"stale write to {path} by {writer}: based on revision {based_on}, current is {current}")
        self.path, self.based_on, self.current, self.writer = path, based_on, current, writer


def now():
    return dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")


class VersionedStore:
    def __init__(self, tools, path, trace=None, log_path="state/store_log.jsonl"):
        self.tools, self.path, self.trace, self.log_path = tools, path, trace, log_path
        self.target = tools.policy.check_write(path)
        self.lock_path = tools.policy.check_write(path + ".lock")

    def read(self):
        """{"revision": int, ...}; revision 0 and data None when the file doesn't exist yet."""
        if not os.path.exists(self.target):
            return {"revision": 0, "data": None}
        with open(self.target, encoding="utf-8") as f:
            return json.load(f)

    def write(self, based_on, data, writer, note=""):
        os.makedirs(os.path.dirname(self.target), exist_ok=True)
        if self.trace:
            self.trace.write(self.path + ".lock", via="store")
        with open(self.lock_path, "a") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            try:
                current = self.read()["revision"]
                if current != based_on:
                    self._log("rejected", writer, based_on, current, note)
                    raise StaleWrite(self.path, based_on, current, writer)
                record = {"revision": based_on + 1, "written_by": writer, "written_at": now(),
                          "based_on": based_on, "data": data}
                body = (json.dumps(record, indent=1, sort_keys=True) + "\n").encode("utf-8")
                tmp = self.tools.policy.check_write(self.path + ".tmp", size=len(body))
                with open(tmp, "wb") as f:
                    f.write(body)
                    f.flush()
                    os.fsync(f.fileno())
                os.replace(tmp, self.target)
                name = os.path.basename(self.path).rsplit(".", 1)[0]
                hist_rel = f"state/history/{name}.r{based_on + 1}.json.gz"
                hist = self.tools.policy.check_write(hist_rel)
                os.makedirs(os.path.dirname(hist), exist_ok=True)
                with open(hist, "xb") as f:
                    f.write(gzip.compress(body, mtime=0))
                if self.trace:
                    self.trace.write(self.path + ".tmp", via="store")
                    self.trace.write(hist_rel, via="store")
                self._log("committed", writer, based_on, based_on + 1, note)
                return based_on + 1
            finally:
                fcntl.flock(lock, fcntl.LOCK_UN)

    def _log(self, result, writer, based_on, revision, note):
        entry = {"t": now(), "file": self.path, "writer": writer, "based_on": based_on, "revision": revision,
                 "result": result, "note": note}
        log = self.tools.policy.check_write(self.log_path)
        with open(log, "a", encoding="utf-8") as f:
            f.write(json.dumps(entry) + "\n")
        if self.trace:
            self.trace.event("store", **entry)
            self.trace.write(self.path if result == "committed" else self.log_path, via="store")
            if result == "committed":
                self.trace.write(self.log_path, via="store")


__all__ = ["VersionedStore", "StaleWrite", "PolicyViolation"]
