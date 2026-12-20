# 5. Gates

- **The rules (my words):** [APPROVAL.md](../APPROVAL.md) A1–A7: the proposal and scope (Dec 13, two boards,
  Supriya), a 30-minute expiry from when it is shown (G1), only I approve (A2), the fingerprint over title,
  location, pay, sponsorship wording, description and availability (A3), no / not yet / escalate (A4, G3), the
  evaluation set (A5), the attention budget of five (A6).
- **The code:** [agent5/gate.py](../agent5/gate.py) (`show`, `approve`, `release`); every rule cites its ID.
- **The tests:** [tests/test_gate.py](../tests/test_gate.py) (23), [tests/test_gate_interactive.py](../tests/test_gate_interactive.py) (8),
  [tests/test_failure.py](../tests/test_failure.py) (5), [tests/test_skipsplit.py](../tests/test_skipsplit.py) (2).
- **Who can approve (changed on 2026-12-13, `b64f0c50`):** `gate approve` now refuses unless it runs at an
  interactive terminal, then asks the person to type their name, the fingerprint's first 12 characters, a
  statement and APPROVE; the record says how it was entered and how many seconds passed between the prompt and
  APPROVE. Claude Code ran it from its own shell and was refused
  ([evidence](../evidence/claude-code-cannot-approve-2026-12-13T22-14-58Z/output.txt)). Its limits, both tested: a
  program can open a pseudo-terminal and type the answers, and Python code can call `approve()` directly. It
  proves a terminal, not a person. The two earlier approvals (19:13:11Z, 19:20:56Z) were typed by Claude Code at
  my instruction, before this change, and stay as recorded. After it, I ran a fresh live collection and typed
  the approval myself: the first proposal (`be88c1b7…`) expired unapproved after three refused attempts (a
  10-character prefix, another form of my name, then the 30-minute expiry); the next (`d43c88be…`) I approved at
  23:05:41Z, 125.8 seconds after the prompt, and released after a live recheck (23:05:59Z).
- **The log:** [approvals/gate-log.jsonl](../approvals/gate-log.jsonl), append-only: every show, approval,
  refusal and release.
- **What happens when one posting changes:** [the PLANTED change demo](../evidence/fingerprint-change-8041054003-2026-12-13T19-25-20Z/change-result.json):
  one pay figure changed in a copy of the real run; the fingerprint changed (fields `pay`, `description_sha256`);
  my real yes was refused at approve and at release (claim C13).
- **No / not yet / someone else:** closed or contradicted postings are refused; unchecked availability or a failed
  audit is "not yet"; sponsorship questions are escalated to "employer or recruiter" and recorded, never sent (G3).
  The live runs exercised "not yet" for a missing run (`7ef88450`, and again for a typed placeholder at
  22:20:49Z) and the escalation on the real posting. "No" was exercised by the simulated 404, the tests and, on a
  real proposal, by my three refused approval attempts (22:22:55Z too-short prefix, 23:00:34Z another name,
  23:01:17Z expired); no reviewed posting was refused on its content in a live run.
- **Skip rate, evaluation set:** v1 11 of 14 (78.6%) ([eval/RESULT.md](../eval/RESULT.md), kept unchanged).
  v3, the latest ([eval/RESULT-v3.md](../eval/RESULT-v3.md)): judged by the filter and gate 9 of 12 skipped or
  deferred (75.0%; P1 deferred); closed or unlisted 3 of 3; combined 12 of 15 (80.0%); agreement with my blind
  labels 12 of 15. Still wrong: P4 (an implausible salary) kept; E6 ("Software Engineer II") skipped; P1 deferred
  where I labeled SKIP.
- **Evaluation v4, postings I chose:** 10 real postings from the latest run, my blind labels committed first
  ([LABELS-v4.md](../eval/v4/LABELS-v4.md)): the agent skipped 10 of 10, my labels 9 of 10; agreement 9 of 10. The one
  disagreement, #45 "Solutions Architect" (Cambridge), I labeled KEEP and the filter skipped on its title
  ([RESULT-v4.md](../eval/v4/RESULT-v4.md)).
- **Skip rate, live runs, filter and gate apart:** all four Dec 13 runs: the filter skipped 176 of 177 (153 no
  qualifying role phrase, 20 seniority terms, 3 title levels), the gate 0 of the 1 kept; the gate's content rules
  (sponsorship restriction, conflicting locations) match 0 of all 177 postings (skip split:
  [18:56](../evidence/skip-split-2026-12-13T18-56-41Z-live.md), [19:14](../evidence/skip-split-2026-12-13T19-14-09Z-live.md),
  [22:20](../evidence/skip-split-2026-12-13T22-20-40Z-live.md), [23:01](../evidence/skip-split-2026-12-13T23-01-39Z-live.md)).
  On real data every skip came from the filter.
- **Attention budget (A6):** the four real runs of 2026-12-13 never reached five: the liveness budget then
  rechecked at most two kept postings, and the rest were deferred (F2). Ashwin raised it to five on 2026-12-13
  (below); no live run has kept more than one posting since. A **PLANTED** queue of nine (eight copies of the real kept posting, marked live
  without any request, in a copy of the recovery run): five reviewed, four deferred for attention
  ([attention-result.json](../evidence/attention-overflow-8-2026-12-13T22-16-23Z/attention-result.json)).
- **Liveness budget decision (Ashwin's words, typed in chat on 2026-12-13, pasted verbatim by Claude Code).**
  Asked whether to keep the liveness budget at two (shortly before 19:36 ET):
  > I would raise the liveness budget from two to five to match my attention budget, while keeping the overall request and time limits. Anything that cannot be verified within those limits should be deferred.

  Told by Claude Code that five would exceed the 12-attempt total, which the config refuses to load (before the
  commit that applied it):
  > I approve increasing the total request budget to 15 and the liveness budget to 5. Keep the existing 120-second time limit. Any posting that cannot be verified within these limits should be deferred.

  Applied by Claude Code in [config/budgets.json](../config/budgets.json) (`max_attempts` 15, `liveness.initial` 5,
  `wall_seconds` 120 unchanged). Two tests that encoded the old budget were updated, not removed
  (`test_attention_budget_reviews_five_and_defers_the_rest`, `test_F2_three_kept_on_one_board_all_checked_within_liveness_five`).
- **Real date-boundary failure (A1):** a fresh live run Ashwin started at 19:51 ET on December 13 was dated
  2026-12-14 UTC; `gate show` and his typed `gate approve` both escalated it as out of scope, and nothing was
  approved. His prediction was committed before the run; the record and his review are in
  [CONTROLLED-FAILURE.md](../CONTROLLED-FAILURE.md). The scope date is UTC; the gate states no timezone.
- **Earlier gates:** JS2's [GATE.md](../../js2-loop-tools-diff/GATE.md); JS4's S7 approval in
  [agent5/approve.py](../agent5/approve.py) (kept, not used in JS5).
