"""Serialized run trace: one lock, one JSON line per event, appended and fsynced at once,
so a killed run still leaves every event written before the kill."""

import json
import os
import threading
from datetime import datetime, timezone


def utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%fZ")


class Trace:
    def __init__(self, path, elapsed, now=utc_now):
        self.path = path
        self.elapsed = elapsed
        self.now = now
        self.lock = threading.Lock()
        self.events: list[dict] = []

    def event(self, operation: str, *, worker=None, board=None, **details) -> dict:
        with self.lock:
            record = {"seq": len(self.events) + 1, "elapsed_s": round(self.elapsed(), 3), "at": self.now(),
                      "worker": worker, "board": board, "operation": operation, **details}
            self.events.append(record)
            line = (json.dumps(record, ensure_ascii=False, sort_keys=False) + "\n").encode("utf-8")
            fd = os.open(self.path, os.O_WRONLY | os.O_CREAT | os.O_APPEND | getattr(os, "O_NOFOLLOW", 0), 0o644)
            try:
                os.write(fd, line)
                os.fsync(fd)
            finally:
                os.close(fd)
            return record
