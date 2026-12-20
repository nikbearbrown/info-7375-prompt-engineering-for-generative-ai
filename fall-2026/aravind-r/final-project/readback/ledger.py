"""Append-only, hash-chained ledger (CONTRACT.md §5).

One event per line in <run>/ledger.jsonl. Each object carries seq (from 1), ts_utc, run_id,
type, payload, prev_sha256 (null on line 1) and sha256. sha256 is the SHA-256 of the object
without its sha256 field, as sorted-key UTF-8 JSON with literal Unicode and compact
separators. verify() catches edited lines and broken links; detecting truncation or a full
rewrite needs an independently saved final hash and count (see head()).
"""
import datetime as dt
import json
import os
from pathlib import Path

from .canon import canonical, sha256_hex

FIELDS = {"seq", "ts_utc", "run_id", "type", "payload", "prev_sha256", "sha256"}


class LedgerError(Exception):
    pass


def _now():
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%fZ")


def _hash(entry):
    body = {k: v for k, v in entry.items() if k != "sha256"}
    return sha256_hex(canonical(body))


class Ledger(object):
    def __init__(self, path, run_id, clock=_now):
        self.path = Path(path)
        self.run_id = run_id
        self.clock = clock
        self.seq = 0
        self.last = None
        if self.path.exists() and self.path.stat().st_size:
            if not Ledger.verify(self.path):
                raise LedgerError("%s fails verification; refusing to append" % self.path)
            entries = Ledger.read(self.path)
            if entries[0]["run_id"] != run_id:
                raise LedgerError("%s belongs to run %r, not %r" % (self.path, entries[0]["run_id"], run_id))
            self.seq = entries[-1]["seq"]
            self.last = entries[-1]["sha256"]

    def append(self, type, payload):
        entry = {
            "seq": self.seq + 1,
            "ts_utc": self.clock(),
            "run_id": self.run_id,
            "type": type,
            "payload": payload,
            "prev_sha256": self.last,
        }
        entry["sha256"] = _hash(entry)
        line = canonical(entry) + b"\n"
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with open(str(self.path), "ab") as f:
            f.write(line)
            f.flush()
            os.fsync(f.fileno())
        self.seq, self.last = entry["seq"], entry["sha256"]
        return entry

    def record(self, event):
        """Adapter for GuardedReader/GuardedWriter: event is {"type", "payload"}."""
        return self.append(event["type"], event["payload"])

    def head(self):
        return {"count": self.seq, "sha256": self.last}

    @staticmethod
    def read(path):
        with open(str(path), "rb") as f:
            return [json.loads(line) for line in f.read().decode("utf-8").splitlines()]

    @staticmethod
    def verify(path):
        try:
            raw = Path(path).read_bytes()
        except OSError:
            return False
        if raw and not raw.endswith(b"\n"):
            return False
        prev = None
        for n, line in enumerate(raw.split(b"\n")[:-1] if raw else [], 1):
            try:
                entry = json.loads(line.decode("utf-8"))
            except (ValueError, UnicodeDecodeError):
                return False
            if not isinstance(entry, dict) or set(entry) != FIELDS:
                return False
            if entry["seq"] != n or entry["prev_sha256"] != prev:
                return False
            if entry["sha256"] != _hash(entry):
                return False
            prev = entry["sha256"]
        return True
