"""Run budgets (PLAN.md section 5), checked BEFORE each action.

Claude calls, postings sent to Claude and notes writes come from
config/js4_budgets.json. Requests and the per-request timeout are inherited
from config/budgets.json. The clock is injectable for tests.
"""

import json
import time
from pathlib import Path

from agent import policy

JS4_BUDGETS = Path("config") / "js4_budgets.json"
GATE_BUDGETS = Path("config") / "budgets.json"
JS4_KEYS = ("max_claude_postings", "max_claude_calls",
            "max_notes_writes_per_worker", "max_run_seconds")


class BudgetExhausted(Exception):
    def __init__(self, limit, detail=""):
        self.limit = limit
        super().__init__(f"budget {limit} reached" +
                         (f": {detail}" if detail else ""))


def _load(path, root):
    return json.loads(policy.read_bytes(path, root).decode("utf-8"))


def load_limits(root=policy.ROOT):
    js4 = _load(JS4_BUDGETS, root)
    gate = _load(GATE_BUDGETS, root)
    limits = {}
    for key in JS4_KEYS:
        value = js4.get(key)
        if not isinstance(value, int) or isinstance(value, bool) or value < 0:
            raise ValueError(f"{JS4_BUDGETS}: {key} must be an integer >= 0")
        limits[key] = value
    limits["max_requests"] = gate["max_requests"]
    limits["max_request_seconds"] = gate["max_request_seconds"]
    return limits


class Budget:

    def __init__(self, limits, clock=time.monotonic):
        self.limits = dict(limits)
        self.clock = clock
        self.started = clock()
        self.used = {"claude_calls": 0, "requests": 0, "notes_writes": {}}

    def check_time(self):
        elapsed = self.clock() - self.started
        if elapsed >= self.limits["max_run_seconds"]:
            raise BudgetExhausted("max_run_seconds", f"{elapsed:.0f}s")

    def take_claude_call(self):
        self.check_time()
        if self.used["claude_calls"] >= self.limits["max_claude_calls"]:
            raise BudgetExhausted("max_claude_calls")
        self.used["claude_calls"] += 1

    def take_request(self):
        self.check_time()
        if self.used["requests"] >= self.limits["max_requests"]:
            raise BudgetExhausted("max_requests")
        self.used["requests"] += 1

    def take_notes_write(self, worker):
        n = self.used["notes_writes"].get(worker, 0)
        if n >= self.limits["max_notes_writes_per_worker"]:
            raise BudgetExhausted("max_notes_writes_per_worker", worker)
        self.used["notes_writes"][worker] = n + 1

    def remaining_claude_calls(self):
        return self.limits["max_claude_calls"] - self.used["claude_calls"]
