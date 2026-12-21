"""CONTRACT §8: the budget (stages 1 and 3 combined, machine time only) and the stop reasons."""
import json
from pathlib import Path

DEFAULTS = {"max_requests": 1500, "max_llm": 120, "max_seconds": 90 * 60}


class StopRun(Exception):
    """A designed exit. `reason` is one of the stop reasons in CONTRACT §8."""
    def __init__(self, reason: str, detail: str = ""):
        super().__init__(f"{reason}: {detail}" if detail else reason)
        self.reason, self.detail = reason, detail


class Budget:
    def __init__(self, clock, max_requests=None, max_llm=None, max_seconds=None,
                 used_requests=0, used_llm=0, used_seconds=0.0):
        self.clock = clock
        self.max_requests = DEFAULTS["max_requests"] if max_requests is None else max_requests
        self.max_llm = DEFAULTS["max_llm"] if max_llm is None else max_llm
        self.max_seconds = DEFAULTS["max_seconds"] if max_seconds is None else max_seconds
        self.used_requests, self.used_llm, self.used_seconds = used_requests, used_llm, used_seconds
        self._t0 = None

    # machine time: only while a machine stage (1 or 3) is running; stage 2 never starts the clock
    def start_stage(self):
        self._t0 = self.clock.mono()

    def end_stage(self):
        if self._t0 is not None:
            self.used_seconds += self.clock.mono() - self._t0
            self._t0 = None

    def elapsed(self) -> float:
        return self.used_seconds + ((self.clock.mono() - self._t0) if self._t0 is not None else 0.0)

    def check_time(self):
        if self.elapsed() > self.max_seconds:
            raise StopRun("budget-time", f"{self.elapsed():.0f}s of machine time > {self.max_seconds}s")

    def charge_request(self):
        self.check_time()
        if self.used_requests >= self.max_requests:
            raise StopRun("budget-requests", f"{self.used_requests} of {self.max_requests} HTTP requests used")
        self.used_requests += 1

    def charge_llm(self):
        self.check_time()
        if self.used_llm >= self.max_llm:
            raise StopRun("budget-llm", f"{self.used_llm} of {self.max_llm} LLM calls used")
        self.used_llm += 1

    def to_dict(self):
        return {"max_requests": self.max_requests, "max_llm": self.max_llm, "max_seconds": self.max_seconds,
                "used_requests": self.used_requests, "used_llm": self.used_llm,
                "used_seconds": round(self.used_seconds, 3)}

    @classmethod
    def load(cls, path, clock, overrides=None):
        d = json.loads(Path(path).read_text(encoding="utf-8")) if Path(path).exists() else {}
        d.update({k: v for k, v in (overrides or {}).items() if v is not None})
        return cls(clock, **{k: d[k] for k in ("max_requests", "max_llm", "max_seconds", "used_requests",
                                                 "used_llm", "used_seconds") if k in d})
