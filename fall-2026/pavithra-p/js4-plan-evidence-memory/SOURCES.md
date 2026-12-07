# SOURCES: Job-Search Agent 4

## What I used

| Source | Used for | Terms |
|---|---|---|
| The JS4 assignment brief and course Chapters 10 to 12 | the task, the sign-off template, the grading parts | course material |
| My JS3 work, `fall-2026/pavithra-p/js3-filter-tool-score/` at `3ba9255` | the starting point: the collector, the filter, the permission policy, the tool server and the persona, copied unchanged in `9be450e` (one later fix to `agent/collection.py`, README.md) | my own work |
| My JS3 run `20261125T204144Z` (Day 0) | memory version 1, loaded by step I0 after the sha256 of each saved response matched JS3 commit `3ba9255` (SEEDED) | my own work |
| [Greenhouse Job Board API](https://developers.greenhouse.io/job-board.html): `boards-api.greenhouse.io/v1/boards/{board}/jobs?content=true` and `.../jobs/{id}?pay_transparency=true` | Pinterest and Figma: the list, and the per-posting lookup for C1 and C5 | public, no login, GET only |
| [Lever Postings API](https://github.com/lever/postings-api): `api.lever.co/v0/postings/{company}?mode=json` and `.../{company}/{id}?mode=json` | Spotify, and `no-such-board` (fails on purpose) | public, no login, GET only |
| Ashby public job posting API: `api.ashbyhq.com/posting-api/job-board/{board}?includeCompensation=true` | Ramp, including the `compensation` field for C5 | public, no login, GET only |
| [The Reallocation Engine](https://github.com/nikbearbrown/the-reallocation-engine) `search/examples/aarav-patel/`, commit `d08afdd` | the fictional persona (renamed Rohan Mehta in JS1) | course repository |
| Python 3.13 standard library | all code and tests | PSF licence |
| Claude Code (2.1.337 on 2026-12-06), model `claude-opus-5-5` | the build (below), and `claude -p` for steps S6 and S9 | my NEU Claude Code access |
| ChatGPT | Reviewer 2 of PLAN.md v1.0 and its re-check (`review/`); a strict review of the finished folder on 2026-12-06 | my own account |
| curl, run outside the agent on 2026-12-07 01:59 UTC | the check that Day 2's unchanged board lists were not a cache (MEMORY-RESULTS.md section 5) | public endpoints |

To see the expected depth, Claude Code read the summaries of three classmates' JS4 folders in the course repository (`smit-p`, `prasad-s`, `pavan-m`). No text or code was taken from them.

## What I made

* Approved PLAN.md v1.1 before any code or run ("Approve, commit", `0cbad1d`), after my own three checks on v1.0 (PLAN.md section 8: "1 yes, 2 yes, 3 no").
* Chose the premortem failure (a watcher killed in the middle of a write, option b of three) and made the prediction before the build: "I think the notebook stays safe" (`e6e3c53`).
* Moved the run dates when the assignment was postponed (PLAN.md section 9, A1).
* Decided to keep prompt `claims-v1` for Day 2 after 2 of 8 Day 1 answers were rejected as fenced (A3), so Day 2 tests the reviewed plan.
* Approved every commit before it was made.
* Checked two results by hand in my browser on 2026-12-06 (screenshots in `evidence/hand-checks/`).
* My decision on a check result (EVIDENCE.md section 5), the sign-off checks and signature, the driver's seat line, and the reflection lines in FRICTIONAL.md, in my own words. Two phrases come from corrections Claude Code suggested ("left the travel requirement out of its one-word answer", "Claude's 'not stated' pay answer"), which I adopted.

## What Claude contributed

Claude Code (Opus 5.5) in this session:
* drafted PLAN.md v1.0, the fix table and v1.1 from my JS3 agent, the brief and the two reviews, and the first drafts of every document here;
* ran the one probe of the public APIs before the plan (`probes/probe-2026-11-30.txt`);
* wrote all the new code in `agent4/` and `scripts/`, `plan.json`, the broken plan fixture, and all 63 JS4 tests;
* ran the Day 1 and Day 2 runs, the premortem trigger, the injection demo and the diffs, and recorded the results;
* found and reported: the 2 fenced answers (A3), the false-alarm flags (A4), the unchanged boards on Day 2 (checked with curl), and the 6 JS3 tests that broke after the Day 1 run (fixed in `agent/collection.py`);
* after a strict TA-style review of the finished folder by a fresh Claude agent on 2026-12-06: fixed C3-loc (A6) and wrote `scripts/recheck_c3_location.py`, corrected the docs it found wrong or overstated, saved the plan-check and curl outputs in `evidence/`, and cropped my two screenshots to the address bar and the page.

Reviewer 1 was a fresh Claude agent with none of my conversation (`review/review-1-claude-2026-11-30.md`).

Claude (`claude-opus-5-5` through `claude -p --tools ""`) answered:
* Day 1: 8 claims calls (6 valid, 2 rejected as fenced) and 1 summary call;
* the injection demo: 1 claims call on a SIMULATED posting;
* Day 2: 1 summary call, with the 8 claims answers reused from Day 1 by prompt hash.

Every Claude answer shown in these documents is one the agent actually got, saved with its date under `runs/<run id>/claude/`.

## What was not used

No other model provider, no package outside the Python standard library, no login to any site, and no real résumé. The agent never applied, emailed or messaged anyone.
