"""The run's trace: every step, every event, and every write, with the step that made it.

S10 (the runtime write audit) and C4 (report totals) read only this trace. TracingTools records each
file write through the tools; the versioned store records its own writes. Nothing is counted in the
summary that isn't an event here.
"""
import json
import time

from tools import Tools


class Trace:
    def __init__(self, clock=time.monotonic):
        self.clock, self.start, self.events, self.step = clock, clock(), [], None

    def enter(self, step):
        self.step = step
        self.event("step", step=step)

    def event(self, kind, **fields):
        self.events.append({"t": round(self.clock() - self.start, 3), "step": self.step, "event": kind, **fields})

    def write(self, path, via="tools"):
        self.event("write", path=path, via=via)

    def jsonl(self):
        return "".join(json.dumps(e, sort_keys=True) + "\n" for e in self.events)


class TracingTools(Tools):
    """Tools whose every write is recorded in the trace, under the step that made it."""

    def __init__(self, policy, trace):
        super().__init__(policy)
        self.trace = trace

    def write_bytes(self, path, data, overwrite=False):
        target = super().write_bytes(path, data, overwrite=overwrite)
        self.trace.write(path)
        return target
