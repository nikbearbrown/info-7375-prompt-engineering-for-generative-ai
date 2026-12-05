# SOURCES

## Executive summary

This file says where each part of Job-Search Agent 5 came from: what was reused, what Smit decided,
and what Claude (Claude Code, model Opus 5.5) produced. In short: Claude wrote all code, tests and
documents, ran every command, and reviewed the work as a separate agent. Smit made every decision
that a person must own: the approval rules, both approvals of the real shortlist, the failure
prediction, the audit predictions, a verdict on each review finding, the Gap Account, and the
decision to narrow.

## Used (not written for this assignment)

| Source | What was used |
|---|---|
| Job-Search Agent 4 (`../js4-plan-evidence-memory`, my earlier work) | `src/agent.py`, `memory.py`, `checks.py` copied (one line changed in `agent.py`, two sentence-splitting rules added after the review); its plan (`PLAN-from-js4.md`), budgets, board config, and memory at version 4 |
| Job-Search Agent 3 (`../js3-filter-tool-score`) | `src/filter.py`, `src/postings.py` (via JS4), and the fictional persona |
| Job-Search Agents 1–2 | the earlier layers the packet links to (JS1 only through its open pull request #29) |
| *The Reallocation Engine* | the persona's origin and the per-posting liveness idea; no code |
| Madison | **not used**: the persona is fictional, so there was nothing about a real person to verify |
| Greenhouse, Lever, Ashby public job-board APIs | the postings of 2026-12-03 and the single-posting lookups |
| Python 3.12 standard library; Claude Code CLI 2.1.323 | toolchain |

## Decided and done by me (Smit P.)

- The approval rules (2026-12-03): approver (me only), escalation contact (a TA), expiry (72 hours),
  attention budget (10 items).
- The register's choices: who can pause (anyone; only I resume), retention (30 days locally),
  the deferral case (visa wording).
- The controlled-failure prediction (a stale yes), committed before the run.
- **Both approval decisions** on the real shortlist: proposal `cee973cc…` and recovery proposal
  `eb5cbf43…`, given in the Claude Code session on 2026-12-03 after Claude showed each claim.
- The audit predictions (committed before the review), a verdict on each of the 15 review findings
  (5 genuine), and the two Gap Account items.
- The decision (**narrow**) and the two transfer choices.
- Review and signature of the sign-off. **Not done yet.**
- My own entries in FRICTIONAL.md. **Not done yet.**

## Contributed by Claude (Claude Code, Opus 5.5, sessions of 2026-12-03 to 2026-12-05)

- All new code (`src/gate.py`, `use.py`, `embarrass.py`, `controlled_failure.py`, `claim_graph.py`,
  `check_links.py`, `retention.py`) and all tests; the write-up of every document, including the
  wording of the decision's reasons and of the Gap Account.
- The details marked **[defined by Claude]** in APPROVAL.md, the evaluation set's real and seeded
  postings, and the trigger design (including the first, flawed trigger).
- The cold review: a separate Claude agent read the folder offline and read-only on 2026-12-04, and
  its findings are in `packet/09-audit-note.md`. Claude also made the fixes for the findings Smit
  judged genuine, and the factual wording corrections.
- Running the live collection, the gate, the evaluation set, the trigger, the recovery, and the
  re-checked use, and recording Smit's decisions in `approval.json` files, with a note in each saying so.
- The model answering inside the agent (the run summary) was `claude-sonnet-5-5`
  (`runs/live-20261203/summary-claude.json`, $0.009). Its reply is data, not authorship.
