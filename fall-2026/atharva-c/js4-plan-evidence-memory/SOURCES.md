# SOURCES.md

## AI Assistance & Section Attribution (JS4)

- **Code, tests, and initial documentation drafts:** Claude (Opus 5.5) wrote the JS4 modules, the 62 `unittest` tests (including the 12 for the v1.3 pay fix), and the initial drafts of the documentation files, and ran the logged execution runs; a separate Claude subagent produced the initial `PLAN.md` v1.0 review (`review/claude-review-2026-11-29.md`).
- **Human verification, edits, and remaining Claude-drafted sections:** I (Atharva) reviewed the plan, verified 4 of the 13 review checks myself (rows 1, 6, 7, 12 in `REVIEW.md`), re-ran the tests and `agent.verify` (`SIGNOFF.md`), manually checked `affirm:8005408003` (`404`) and `affirm:8017340003` (discovering the two-tier pay and application-form sponsorship gaps), and on 2026-12-05 `robinhood:7263592` and `wealthfront:f5a0963a-…` (pay matched v1.3; found the Lever one-city location gap), wrote the `"In my own words"` section of `FRICTIONAL.md`, and rewrote the headers and opening sections of `README.md`, `EVIDENCE_MATRIX.md`, `MEMORY.md`, and `WORKERS.md`. The following sections remain Claude-drafted text that I read and verified against the code and run outputs:
  - `README.md`: the two paragraphs between `Commands` and `Committed Runs` (`What each does, in order` and `Re-running changes state`)
  - `MEMORY.md`: from `"The stored version stayed at 2..."` through the end of the file
  - `WORKERS.md`: from `"Every one of A's 4 errors..."` through the end of the file
  - `SOURCES.md`: the remainder of this file outside this attribution section

## Code and data I started from

| Source | What I used | How |
| :--- | :--- | :--- |
| My JS3 (`../js3-filter-tool-score/`, branch `js3-filter-tool-score`, last commit `aa0d87a`) | `agent/loop.py`, `postings.py`, `filter.py`, `skills.py`, `policy.py`, `__init__.py`; persona; `boards.json`; `budget.json`; `labels/dev.csv`, `labels/heldout.csv`; `evidence/run-20261123-185425Z` → `seed/` | Copied in `3586d97`. Only `policy.py` and `budget.json` were changed afterwards (diff visible in `git log -p`). JS3 itself built on my JS1/JS2 |
| Greenhouse Job Board API, Lever Postings API (public, no key) | Board lists (`/v1/boards/{b}/jobs?content=true`, `/v0/postings/{b}?mode=json`) and single postings (`/v1/boards/{b}/jobs/{id}`, `/v0/postings/{b}/{id}`) | GET only, allow-listed, 3 + 20 requests on Day 2, plus 20 unplanned liveness GETs in the stale-write rerun (`PLAN.md` v1.2). The single-posting URL patterns came from Claude; the 200/404 behaviour was observed in `liveness.jsonl`, not taken from documentation |
| Reallocation Engine, Lectern | Not used | Named in the assignment as possible starting points. I started from my own JS3 instead |

## What Claude contributed (Claude Code desktop, Opus 5.5, session of 2026-11-29/30)

| Part | Claude's role | My role |
| :--- | :--- | :--- |
| `PLAN.md` v1.0, `plan.json` | Drafted both from my JS3 code and the assignment text | Chose the starting point and the two-day design (seeded Day 1, live Day 2); accepted the plan and signed off on 2026-11-30 |
| Plan review | A fresh Claude subagent reviewed v1.0; its full report is in `review/` | Re-ran the checks for rows 1, 6, 7 and 12 myself on 2026-11-30; the other 9 rows rely on Claude's check (`REVIEW.md`) |
| PLAN v1.1 / v1.2, `REVIEW.md` | Drafted from the review and from what the runs found | Decided every review row and accepted all 4 budget keys (`REVIEW.md`) |
| All code in `agent/` beyond the JS3 copies; all 62 tests | Wrote them. Tests-first for `memory.py` (`bacab72` before `874f287`) and for diff/edges/claims/verify/notes (`12b1f6d` before `b0d3239`). The tests for liveness, scorers, plan_check and run.py were written **after** the code | Checked the code through the tests, `agent.verify` and my hand checks; I did not review every module line by line |
| Running everything (Day 1, Day 2 live, premortem, planted errors, stale write) | Ran all of it in this session | Re-ran the 50 tests and `agent.verify` (123/123) myself on 2026-11-30; opened `affirm:8005408003` (404) and read `affirm:8017340003` by hand |
| All Markdown write-ups | Drafted | Rewrote most sections in my own words; the sections still in Claude's draft are listed at the top of this file |
| v1.3 pay-tier fix (after the runs) | Wrote the 12 tests first (`a333a03`), then `extract_pay_tiers`, `check_pay_tiers` and `agent.paytiers` (`40fbc73`) | Found the missed second pay tier by reading `affirm:8017340003`; asked for the fix |
| The `claude -p` summary-writer test | Wrote `agent/claude_summary.py` and ran it once; the call failed authentication | — |

No Claude response is shown as successful output anywhere in this folder except the review, which is verbatim with its date.
