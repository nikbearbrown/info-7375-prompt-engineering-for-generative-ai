"""Run trace: one JSON object per line.

Every event is kept in memory (`events`) so tests and the report can read
it. If a path is given, each event is also appended to that file, which is
created through agent.policy (inside out/ only, never overwritten).
"""

import json
from datetime import datetime, timezone

from agent import policy


class Trace:

    def __init__(self, path=None, root=policy.ROOT):
        self.events = []
        self.path = path
        self._handle = policy.open_new_text(path, root) if path else None

    def log(self, event, **fields):
        record = {"t": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                  "event": event, **fields}
        self.events.append(record)
        if self._handle:
            self._handle.write(json.dumps(record, sort_keys=True,
                                          default=str) + "\n")
            self._handle.flush()
        return record

    def of(self, event):
        return [e for e in self.events if e["event"] == event]

    def close(self):
        if self._handle:
            self._handle.close()
            self._handle = None
