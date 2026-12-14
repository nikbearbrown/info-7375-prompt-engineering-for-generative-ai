"""The run's budgets, and the evaluation harness's, in one place (GATE.md v0.8 §2; CONTRACT.md v0.14 item 18,
v0.22 item 5).

Budgets live in GATE.md §2 and here, never in the config (§5). agent/run.py and agent/lookup.py
both take them from this module, and a test checks that they agree.
"""

MAX_BOARDS = 5
MAX_REQUESTS = 10  # every attempt counts, retries included
MAX_SECONDS = 60  # per run, fetches and lookups alike (GATE.md v0.5)
MAX_LOOKUPS = 12  # S5's per-posting lookups, the two controls included (GATE.md v0.4)
LOOKUP_MIN_REMAINING = 10  # a lookup starts only with this much of the run left: one timeout

# GATE.md v0.8 §2 (CONTRACT.md v0.22 item 5): the evaluation harness's own budgets, separate from any
# run's, counted the same way. tools/eval_harness.py takes them from here; a test pins them to GATE.md.
HARNESS_MAX_LOOKUPS = 12  # per harness run, the fake-id and known-live controls included
HARNESS_MAX_SECONDS = 60  # per harness run; a lookup starts only with LOOKUP_MIN_REMAINING of them left
