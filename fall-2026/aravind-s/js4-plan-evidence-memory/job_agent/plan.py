"""PLAN.md (JS4): the numbers this plan owns, in one place. A test fails if they differ from PLAN.md's Budgets table.

GATE.md still owns the boards, requests and wall-clock budgets (job_agent/gate.py); a JS4 run reads those from
there. Claude calls are 0 because no JS4 step calls a model.
"""

PLAN_VERSION = "1.1"
WORKERS = ("W1", "W2")
CLAUDE_CALLS = 0
NOTES_PER_RUN = 400
NOTES_REREADS = 1
CHECKER_SECONDS = 60
MAX_PAUSE_SECONDS = 60
FILTER_VERSION = "1.1"

FINISHED, INCOMPLETE, BUDGET_EXHAUSTED = "finished", "incomplete", "budget-exhausted"
REFUSED_EVIDENCE, REFUSED_STALE, ERROR = "refused-evidence", "refused-stale", "error"
EXIT_CODES = {FINISHED: 0, INCOMPLETE: 1, BUDGET_EXHAUSTED: 4, REFUSED_EVIDENCE: 5, REFUSED_STALE: 6}
# Error is 2 (a broken input) or 3 (a refused request or write, or an approval needed and missing), as in GATE.md.
ORDER = (ERROR, REFUSED_STALE, REFUSED_EVIDENCE, BUDGET_EXHAUSTED, INCOMPLETE, FINISHED)
