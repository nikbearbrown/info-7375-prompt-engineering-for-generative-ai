"""PLAN.md section 5. Change ONLY together with PLAN.md's table, in one
commit (tests/test_budgets.py compares them). No flag or variable overrides
these. JS2's collection budgets live in JS2's loop.py, unchanged."""
MAX_COLLECT_RUNS_PER_RUN = 1
MAX_CHECKS_PER_RUN = 5000
MAX_JUDGMENT_CALLS_PER_RUN = 14   # was 10 until 2026-11-30 (FRICTIONAL.md entry 10)
MAX_NOTES_STALE_RETRIES = 1

ALL = ("MAX_COLLECT_RUNS_PER_RUN", "MAX_CHECKS_PER_RUN", "MAX_JUDGMENT_CALLS_PER_RUN", "MAX_NOTES_STALE_RETRIES")


class BudgetExhausted(Exception):
    def __init__(self, budget, limit):
        super().__init__(f"{budget} exhausted (limit {limit})")
        self.budget, self.limit = budget, limit
