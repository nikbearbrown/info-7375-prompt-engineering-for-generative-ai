# SOURCES.md

## AI Assistance & Section Attribution (JS4)

- **Code, tests, and initial documentation drafts:** Claude (Opus 5.5) wrote the JS4 modules, the 62 `unittest` tests (including the 12 for the v1.3 pay fix), and the initial drafts of the documentation files, and ran the logged execution runs; a separate Claude subagent produced the initial `PLAN.md` v1.0 review (`review/claude-review-2026-11-29.md`).
- **Human verification, edits, and remaining Claude-drafted sections:** I (Atharva) reviewed the plan, verified 4 of the 13 review checks myself (rows 1, 6, 7, 12 in `REVIEW.md`), re-ran the tests and `agent.verify` (`SIGNOFF.md`), manually checked `affirm:8005408003` (`404`) and `affirm:8017340003` (discovering the two-tier pay and application-form sponsorship gaps), wrote the `"In my own words"` section of `FRICTIONAL.md`, and rewrote the headers and opening sections of `README.md`, `EVIDENCE_MATRIX.md`, `MEMORY.md`, and `WORKERS.md`. The following sections remain Claude-drafted text that I read and verified against the code and run outputs:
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
| `PLAN.md` v1.0, `plan.json` | Drafted both from my JS3 code and the assignment text | Accept/reject at sign-off; the plan's choices (two days, seeded Day 1, liveness budget) need my confirmation |
| Plan review | A fresh Claude subagent reviewed v1.0; its full report is in `review/` | Must confirm the "Checked how" column of `REVIEW.md` myself |
| PLAN v1.1 / v1.2, `REVIEW.md` | Drafted from the review and from what the runs found | Same |
| All code in `agent/` beyond the JS3 copies; all 62 tests | Wrote them. Tests-first for `memory.py` (`bacab72` before `874f287`) and for diff/edges/claims/verify/notes (`12b1f6d` before `b0d3239`). The tests for liveness, scorers, plan_check and run.py were written **after** the code | Approve; spot-check by reading |
| Running everything (Day 1, Day 2 live, premortem, planted errors, stale write) | Ran all of it in this session | Must re-run at least the test suite and one verify myself |
| All Markdown write-ups | Drafted | Rewrite in my own words (as in JS3) |
| The `claude -p` summary-writer test | Wrote `agent/claude_summary.py` and ran it once; the call failed authentication | — |

No Claude response is shown as successful output anywhere in this folder except the review, which is verbatim with its date.
