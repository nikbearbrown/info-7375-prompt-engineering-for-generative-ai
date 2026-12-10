"""Budgets (PLAN.md §6). The agent reads config/budgets.json; it can never write it (js4.store protects config/).

A Budget is per watcher process. Exhaustion raises BudgetExhausted, which the runner turns into the
DEFER exit (status INCOMPLETE, partial artifacts kept) — never into a fabricated result.
"""
import json
import os
import time


class BudgetExhausted(Exception):
    pass


class Budget:
    def __init__(self, limits, watcher=None):
        self.limits = dict(limits)
        self.watcher = watcher
        self.t0 = time.monotonic()
        self.used = {"requests": 0, "claude_calls": 0, "claude_usd": 0.0}

    @classmethod
    def load(cls, path, watcher):
        with open(path, encoding="utf-8") as f:
            cfg = json.load(f)
        per = cfg["per_watcher"][watcher]
        return cls(dict(per, max_seconds=cfg["max_seconds"], max_retries_per_source=cfg["max_retries_per_source"],
                        request_timeout_seconds=cfg["request_timeout_seconds"],
                        max_response_bytes=cfg["max_response_bytes"]), watcher)

    def seconds(self):
        return time.monotonic() - self.t0

    def left(self, kind):
        return self.limits[f"max_{kind}"] - self.used[kind]

    def take_request(self):
        if self.used["requests"] >= self.limits["max_requests"]:
            raise BudgetExhausted(f"requests: {self.used['requests']} of {self.limits['max_requests']} used")
        if self.seconds() > self.limits["max_seconds"]:
            raise BudgetExhausted(f"seconds: {self.seconds():.0f} > {self.limits['max_seconds']}")
        self.used["requests"] += 1

    def take_claude(self, est_usd):
        if self.used["claude_calls"] >= self.limits["max_claude_calls"]:
            raise BudgetExhausted(f"claude calls: {self.used['claude_calls']} of {self.limits['max_claude_calls']}")
        if self.used["claude_usd"] + est_usd > self.limits["max_claude_usd"]:
            raise BudgetExhausted(f"claude usd: {self.used['claude_usd']:.2f} + {est_usd:.2f} > {self.limits['max_claude_usd']}")
        self.used["claude_calls"] += 1

    def spend_usd(self, usd):
        self.used["claude_usd"] += float(usd or 0)

    def snapshot(self):
        return {"watcher": self.watcher, "limits": self.limits,
                "used": dict(self.used, seconds=round(self.seconds(), 2))}


def worst_case(plan_budget, n_boards, n_tracked_live, n_kept_cap):
    """Requests a watcher could need in the worst case this plan allows (used by js4.plan check)."""
    return n_boards * (1 + plan_budget["max_retries_per_source"]) + n_tracked_live + n_kept_cap
