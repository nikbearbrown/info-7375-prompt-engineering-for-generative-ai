# SOURCES — Job-Search Agent 4

## Data (public endpoints, GET only)
| source | URL | used for |
|---|---|---|
| Stripe (Greenhouse) | `https://boards-api.greenhouse.io/v1/boards/stripe/jobs?content=true` | postings |
| Figma (Greenhouse) | `https://boards-api.greenhouse.io/v1/boards/figma/jobs?content=true` | postings |
| Notion (Ashby) | `https://api.ashbyhq.com/posting-api/job-board/notion` | postings |

Saved raw: `data/raw/2026-11-10/` (from my JS2) and `data/raw/2026-11-25/` (from my JS3) — runs on these are
SEEDED (`data/raw/PROVENANCE.md`). Live day: `data/raw/<date>/` once I run it. No login, applying or messages.

## My own earlier work reused
- `../js3-filter-tool-score/`: boards, allow-list, persona. `../js2-loop-tools-diff/`: 2026-11-10 raw.

## What Claude Code (claude-opus-5-5) contributed
- 2026-11-26: proposed the PLAN.md §1 step table; wrote all code in `jsagent4/`, `run.py`, the 35 tests in
  `tests/test_js4.py`; proposed `config/budgets.json` defaults; wrote README.md; drafted the claim/check/
  failure columns of `evidence/EVIDENCE-MATRIX.md`; wrote prompt-only skeletons for PLAN §2–8, PREMORTEM.md,
  SIGNOFF.md, FRICTIONAL.md.
- 2026-11-26: a smoke test of the code in Claude's scratchpad (not in this folder, not my run): seeded
  11-10→11-25 diff, CAS-off race, planted error. None of those numbers are claimed as results here.

- 2026-11-26 (after my PLAN §2–3 text): changed the code to match it (`memory.ensure`, partial-board handling,
  `listed` vs `live_confirmed`, `state_version` on notes, `jsagent4/edges.py`), and added 14 tests (49 total).
  A second scratchpad smoke test (not in this folder, not my run) checked all 7 edges pass on the seeded days and
  that a corrupted notion file leaves notion's remembered postings untouched.

- 2026-11-26 (after my PLAN §4 rules, at my yes to the restructure): rewrote S6 as one compare-and-set
  `memory.commit`, made the watchers notes-only, made C-LIVE the second `state.json` writer, added rejection with a
  reason for bad JSON or postings, `unknown` for missing text, and an unchecked list on budget stop (54 tests,
  log 03). Updated PLAN §1 rows S4/S6/S7 to match (marked in PLAN), and rewrote the PREMORTEM.md *questions*
  for the S6-vs-C-LIVE setup before I wrote my prediction.
- 2026-11-26: a third scratchpad smoke test (a copy outside this folder, `[ARUNDHATI]` markers replaced by
  placeholders so the gate would open; not my run, no numbers claimed here). It checked: both seeded days end with
  all 7 edges passing; the diff, plant and premortem commands run; and a corrupted notion file gives PARTIAL, with
  notion's remembered postings left untouched.

- 2026-11-30: did the first review of PLAN.md (`evidence/review/01-claude-first-review.md`, R1–R4), each criticism
  tested on a scratch copy. After my §7 answers and §4 rule, wrote 9 failing tests (log 04), then the code
  (`memory.apply_board_status`, `memory.gap`, the gap label in `claims` and `watchers`, `report.diff_days`, `run.py`
  wiring). 63 tests (log 05). Reran R1/R2 on scratch: fixed. Copied my §5 and §7 text into PLAN.md unedited and wrote
  the §8 log row from my answers.

- 2026-11-30, after my gate commit `e399cdc9`: committed the code separately (`e2f746b3`), then ran runs 01–10
  (outputs in `evidence/runs/`), filled the facts table in PREMORTEM.md's Trigger section, and wrote
  `evidence/runs/FINDINGS.md`. The "Claude's read" column there is Claude's reading, not checked by me.

- 2026-11-30, after I asked for a gap check: found that 'silent' work-auth claims were never checked; wrote C-SILENT
  and later C-MENTIONS, tests first (logs 06–09); ran runs 11a and 11b; read all 50 'mentions' quotes and classified
  them (10 real, 40 business sense); updated the matrix (claim/check/failure/why/result columns), FINDINGS, README.

## What I did

*Typed by me in chat 2026-11-30, copied unedited; two wording fixes chosen by me later the same night ("agent rules and limits", "planning decisions, review responses, and counterexample").*

* Made the planning decisions for the agent, including the agent rules and limits, memory behavior, failure handling, and run budgets.
* Wrote PLAN.md planning decisions, review responses, and counterexample, including my review responses, the counterexample, and the changes I wanted made to the plan.
* Ran the R1 and R2 reproduction commands myself and inspected their actual outputs. My results are saved in `evidence/review/02-my-checks.md`.
* Wrote my PREMORTEM prediction before the trigger was run and committed it in `e399cdc9`.
* Reviewed the compare-and-set results and wrote the Prediction vs Result reflection based on the recorded outputs.
* Decided how independent each evidence check is and completed the independence column in `evidence/EVIDENCE-MATRIX.md`.
* My own lookup, 2026-11-30: opened `https://boards-api.greenhouse.io/v1/boards/stripe/jobs/8170920` (memory: listed live as of 2026-11-25; agent's C-LIVE: 404) in my browser. It showed `{"status":404,"error":"Job not found"}`.
* Completed my own sign-off and recorded what I checked, what I did not check, and what I am not claiming.
* Recorded my decisions, changes, and unresolved questions in `FRICTIONAL.md`.

## Other AI assistance

* Claude Code (claude-opus-5-5): Contributed the implementation, tests, documentation drafts, code reviews, and execution of the recorded runs, as detailed above.
* ChatGPT (GPT-6): Helped me understand the assignment requirements, review the evidence, assess the independence of checks, and draft and revise parts of PLAN.md, PREMORTEM.md, SIGNOFF.md, EVIDENCE-MATRIX.md, and SOURCES.md. I reviewed the suggested wording and used it when it reflected my own decisions and work.
* ChatGPT (GPT-6), added 2026-12-01: also helped with `FRICTIONAL.md`. For the 2026-12-01 check of the C-SILENT/C-MENTIONS fix it examined the code, interpreted the test results, and suggested what to record about the Stripe example. Opening `stripe:8319488` and the accept-with-limitations decision were mine.
