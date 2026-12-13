"""Budgets (PLAN.md v2 "Budgets (per run)"). One Budget per run, shared by both workers, with a
per-worker allocation. Every HTTP request, retries included, goes through request()."""
import json
import re
from pathlib import Path

KINDS = {"list": "lists", "check": "per_job_checks", "retry": "retries"}
GLOBAL = {"list": None, "check": "per_job_checks", "retry": "retries"}


class BudgetRefused(Exception):
    pass


class ConfigMismatch(ValueError):
    pass


class Budget:
    def __init__(self, config, clock):
        self.config = config
        self.clock = clock
        self.start = clock()
        self.requests_used = 0
        self.used_by = {w: 0 for w in config["workers"]}
        self._by_kind = {w: {k: 0 for k in KINDS} for w in config["workers"]}
        self._total_kind = {k: 0 for k in KINDS}

    def elapsed(self):
        return self.clock() - self.start

    def time_left(self):
        return self.config["seconds"] - self.elapsed()

    def check_time(self):
        if self.elapsed() >= self.config["seconds"]:
            raise BudgetRefused(f"seconds: {self.elapsed():.1f} >= {self.config['seconds']}")

    def request(self, worker, kind):
        """Count one request of `kind` for `worker`, or raise BudgetRefused (nothing is counted)."""
        if kind not in KINDS:
            raise BudgetRefused(f"unknown request kind {kind!r}")
        if worker not in self.used_by:
            raise BudgetRefused(f"unknown worker {worker!r}")
        self.check_time()
        if self.requests_used >= self.config["requests"]:
            raise BudgetRefused(f"requests: {self.requests_used} used of {self.config['requests']}")
        allowed = self.config["workers"][worker][KINDS[kind]]
        if self._by_kind[worker][kind] >= allowed:
            raise BudgetRefused(f"{worker} {KINDS[kind]}: {self._by_kind[worker][kind]} used of {allowed}")
        cap = GLOBAL[kind] and self.config[GLOBAL[kind]]
        if cap is not None and self._total_kind[kind] >= cap:
            raise BudgetRefused(f"{GLOBAL[kind]}: {self._total_kind[kind]} used of {cap}")
        self.requests_used += 1
        self.used_by[worker] += 1
        self._by_kind[worker][kind] += 1
        self._total_kind[kind] += 1

    def timeout_for(self):
        return min(self.config["request_timeout_seconds"], self.time_left())

    def summary(self):
        return {"requests_used": self.requests_used, "used_by": dict(self.used_by),
                "by_kind": {w: dict(k) for w, k in self._by_kind.items()},
                "elapsed_seconds": round(self.elapsed(), 3)}


def plan_budgets(plan_path):
    """The JSON block under PLAN.md's "## Budgets" heading."""
    text = Path(plan_path).read_text(encoding="utf-8")
    section = text.split("## Budgets", 1)[1]
    m = re.search(r"```json\s*\n(.*?)\n```", section, re.S)
    if not m:
        raise ConfigMismatch("PLAN.md has no json block under '## Budgets'")
    return json.loads(m.group(1))


def load(config_path, plan_path):
    """config/budgets.json, refused unless it equals PLAN.md's values."""
    config = json.loads(Path(config_path).read_text(encoding="utf-8"))
    plan = plan_budgets(plan_path)
    if config != plan:
        raise ConfigMismatch(f"{config_path} differs from PLAN.md: {config} != {plan}")
    return config
