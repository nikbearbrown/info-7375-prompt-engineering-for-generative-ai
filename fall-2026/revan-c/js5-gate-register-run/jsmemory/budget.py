"""PLAN.md §6 budgets and §5 exit codes. Only a dated plan revision changes these numbers."""
from jsloop.budget import Budget

JS4_BUDGET = Budget(max_boards=3, max_requests=4, max_seconds=45.0, request_timeout=8.0, finalize_reserve=2.0)

EXIT_CODES = {"finished": 0, "incomplete": 10, "budget-exhausted": 11, "error": 12, "refused": 13}
