"""Execution budget (plan.md §2). Checked before every model call; persisted across resumes.

The system can spend budget but has no way to raise it (T47). Limits are part
of the Gate 1 hash, so editing them in saved state voids the approval (T24).
"""

import json
import time
from contextlib import contextmanager
from pathlib import Path

DEFAULT_LIMITS = {"max_calls": 12, "max_active_seconds": 600, "max_cost_usd": 1.0, "max_revisions_per_section": 1}
EVAL_TOTAL_USD = 15.0


class BudgetExhausted(Exception):
    """No further model calls are allowed."""


class Budget:
    def __init__(self, limits=None, usage=None):
        self._limits = dict(DEFAULT_LIMITS if limits is None else limits)
        self.usage = {"calls": 0, "active_seconds": 0.0, "cost_usd": 0.0, "overrun": None}
        self.usage.update(usage or {})

    @property
    def limits(self):
        return dict(self._limits)  # a copy: callers cannot raise the budget

    def to_state(self):
        return {"limits": self.limits, "usage": dict(self.usage)}

    @classmethod
    def from_state(cls, data):
        return cls(data["limits"], data["usage"])

    def exhausted_reason(self):
        u, lim = self.usage, self._limits
        if u.get("overrun"):
            return "overrun recorded: " + u["overrun"]
        if u["calls"] >= lim["max_calls"]:
            return f"call budget used ({u['calls']}/{lim['max_calls']})"
        if u["active_seconds"] >= lim["max_active_seconds"]:
            return f"active time used ({u['active_seconds']:.0f}s/{lim['max_active_seconds']}s)"
        if u["cost_usd"] >= lim["max_cost_usd"]:
            return f"spend used (${u['cost_usd']:.4f}/${lim['max_cost_usd']})"
        return None

    def before_call(self, ledger=None):
        reason = self.exhausted_reason()
        if reason is None and ledger is not None:
            reason = ledger.exhausted_reason()
        if reason:
            raise BudgetExhausted(reason)

    def record_call(self, cost_usd=0.0, ledger=None):
        self.usage["calls"] += 1
        self.usage["cost_usd"] = round(self.usage["cost_usd"] + float(cost_usd or 0.0), 6)
        if self.usage["cost_usd"] > self._limits["max_cost_usd"]:
            self.usage["overrun"] = f"reported cost ${self.usage['cost_usd']:.4f} > ${self._limits['max_cost_usd']}"
        if self.usage["calls"] > self._limits["max_calls"]:
            self.usage["overrun"] = "call count above limit"
        if ledger is not None:
            ledger.add(cost_usd)

    @contextmanager
    def active(self):
        """Count wall time spent working; time waiting at a gate is outside this block."""
        start = time.monotonic()
        try:
            yield
        finally:
            self.usage["active_seconds"] = round(self.usage["active_seconds"] + time.monotonic() - start, 3)


class Ledger:
    """Total reported cost across the live evaluation ($15 cap)."""

    def __init__(self, path, total_usd=EVAL_TOTAL_USD):
        self.path = Path(path)
        self.total = total_usd
        self.spent = 0.0
        if self.path.is_file():
            self.spent = float(json.loads(self.path.read_text())["spent_usd"])

    def exhausted_reason(self):
        if self.spent >= self.total:
            return f"evaluation spend used (${self.spent:.4f}/${self.total})"
        return None

    def add(self, cost):
        self.spent = round(self.spent + float(cost or 0.0), 6)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.write_text(json.dumps({"spent_usd": self.spent, "total_usd": self.total}, indent=2))
