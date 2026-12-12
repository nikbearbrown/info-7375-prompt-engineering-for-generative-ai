"""The private gate's numbers (PERSONAL.md, The private gate). They live here and nowhere else in the code.

A private run visits the author's own board list, which is far longer than the course run's five boards, so it
has its own budgets. GATE.md's numbers for course runs are unchanged. tests/test_personal_limits.py fails if a
number here and PERSONAL.md's table disagree. A command-line flag may lower a budget for one run, never raise it.
Everything else (one request at a time, the 30-second request limit, one retry for a transient failure after
5 seconds, no redirects, the three hosts and their paths) is GATE.md's, unchanged.
"""

from __future__ import annotations

from .. import gate

MAX_BOARDS = 200
MAX_REQUESTS = 400  # one per board, plus room for each board's one retry
MAX_CLAUDE_CALLS = 0  # P1 makes no Claude calls: the digest's reasons come from the written rules
MAX_SECONDS = 1800
PAUSE_SECONDS = 1.0  # between two boards, so the job systems see one gentle reader


def budgets() -> gate.Budgets:
    return gate.Budgets(boards=MAX_BOARDS, requests=MAX_REQUESTS, claude_calls=MAX_CLAUDE_CALLS, seconds=MAX_SECONDS)
