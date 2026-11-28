# SOURCES

## Executive summary

This file says where each part of Job-Search Agent 4 came from: what was reused, what Smit decided,
and what Claude (Claude Code, model Opus 5.5) produced. In short: Claude wrote all the code, the
tests and the first drafts of every document, ran every run, and reviewed the plan as a separate
agent. Smit chose the plan's options, judged each of the reviewer's criticisms, made the premortem
prediction before the trigger, reopened one plan rule after a finding, and decided which checks
count as independent.

## Used (not written for this assignment)

| Source | What was used |
|---|---|
| Job-Search Agent 3 (`../js3-filter-tool-score`, my earlier work) | `src/filter.py` and `src/postings.py` copied unchanged; the fictional persona; and the raw responses of its **2026-11-14 live run**, copied unchanged into `runs/live-20261114/` (SHA-256s match its manifest) |
| Job-Search Agent 1 (`js1-contract-and-watch`, pull request #29, not yet merged) | its saved 2026-10-28 Airbnb response, read once to test the "new" claim (`evidence/new-is-not-new-8274152.txt`) |
| *The Reallocation Engine* (github.com/nikbearbrown/the-reallocation-engine) | the idea of a per-posting liveness check against the source; no code |
| Greenhouse, Lever, Ashby public job-board APIs | the postings (2026-11-28) and the single-posting lookups; `config/boards.json` lists the endpoints |
| Python 3.12 standard library (`fcntl`, `multiprocessing`); Claude Code CLI 2.1.323 | toolchain |

## Decided and done by me (Smit Patel)

- The plan's options (2026-11-28): two board watchers, Claude as first reviewer, the tight budgets,
  the planted new-postings count.
- A verdict on each of the reviewer's 12 criticisms (11 accepted, #5 rejected; #3 and #6 accepted
  on a second look after the endpoint check and the assignment's requirement were pointed out) and
  the choice of the headline counterexample (#4).
- The premortem prediction (lost update; the design catches it), committed before the trigger.
- Reopening rule Q1 (3-word quotes) and adding a sponsorship direction after the first replay.
- Whether the workers are independent ("independent inputs only") and which checks count as
  independent (liveness lookup, summary recount).
- Reading README.md, PLAN.md, EVIDENCE.md, MEMORY.md, and WORKERS.md and reviewing
  their supporting tests and saved evidence; confirmed on 2026-11-28.
- Reviewing and confirming the reflection in FRICTIONAL.md and signing the sign-off
  in README.md on 2026-11-28.

## Contributed by Claude (Claude Code, Opus 5.5, session of 2026-11-28)

- All code in `src/` and all tests in `tests/`. `tests/test_memory.py` was committed before the
  first run; the other tests came after the code.
- The write-up of PLAN.md from Smit's choices, every detail marked `[defined by Claude]`, and the
  v1.1 rules from the accepted criticisms.
- The plan review itself: a separate Claude agent read PLAN.md v1.0 cold (`review/`).
- The 5 endpoint GETs that checked two of the reviewer's claims.
- Running both runs, the evidence checks, the trigger and the two seeded demonstrations.
- First drafts of README.md, PLAN.md, PREMORTEM.md (Smit's prediction, Claude's wording),
  EVIDENCE.md, MEMORY.md, WORKERS.md, this file, and the FRICTIONAL.md event log.
- The model answering inside the agent (run summary, sponsorship reading) was `claude-sonnet-5-5`.
  Its replies are data (`runs/live-20261128/summary-claude.json`, `evidence/sponsorship-*.json`),
  not authorship.

## Follow-up document review — 2026-11-28

I confirmed that I completed the document and evidence review and authorized the
sign-off as Smit Patel. The closing reflection records my confirmed review and
acceptance of the project with its stated limitations. Editorial assistance (Codex) was used
to organize the wording. The code, saved live evidence, memory, and historical
decisions were preserved. The original implementation and test contributions remain
attributed above.

The repository-required course validator was also run (by Codex) before these document edits. It
returned failure for existing broken links and non-Python files elsewhere in the course
checkout; the 15 lesson checks and 13 integration tests passed. This follow-up does not
claim the entire repository passes validation.
