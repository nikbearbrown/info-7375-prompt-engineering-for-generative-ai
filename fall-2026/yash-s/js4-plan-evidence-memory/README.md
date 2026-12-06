# Job-Search Agent 4: The Plan, the Evidence, and the Memory

Two watchers check two public job boards, Anthropic (Greenhouse) and OpenAI (Ashby). They follow a plan that was written and reviewed **before** the first run. They support each claim about a posting with evidence that a separate checker re-verifies. They share one versioned memory file and one notes file across days, and a stale write is rejected, not lost.

*This README was drafted by Claude Code on 2026-12-06 from the committed evidence. Past tense means it ran and the evidence is in this folder.*

## Status

| What | When (ET) | Commit |
|---|---|---|
| My FRICTIONAL predictions, PLAN.md v1.0, and two observations found before the review | 2026-11-30 15:30 | `9e85a1b3` |
| Independent plan review (a fresh Claude Code session) | 2026-11-30 15:49 | `568a798c` |
| PLAN.md v1.1, with the CE1 memory fix | 2026-12-05 21:39 | `4bf5440c` |
| Implementation and tests (the race test written, then held) | 2026-12-05 21:56 | `6051f268` |
| **PREMORTEM.md, my five predictions**, committed before the failure was triggered | 2026-12-05 22:20 | `eac5d175` |
| CE1 race triggered, with results and evidence | 2026-12-05 22:25–22:29 | `a8e78c7f` |
| Memory version 1 (S0); **Day 1 LIVE**; S12 passed | 2026-12-05 22:35–22:36 | `f1a9ab2e` |
| Planted-error and injection demonstrations; absence-claim audit | 2026-12-05 22:54–22:56 | `56ad1b8a` |
| **PLAN.md §10, entry A:** 18 wrong Day 1 claims found, rules corrected, S12 check 8 added | 2026-12-05 23:12 | `ec1850c4` |
| **Day 2 LIVE**, two-day diff; S12 passed | 2026-12-06 01:05 | `c592dc5e` |

## What I started from

My own JS2 (collector, path policy, saved state and responses, fictional persona) and JS3 (filter v1.2). They are **read in place and pinned by sha256**; nothing in `../js2-loop-tools-diff/` or `../js3-filter-tool-score/` was changed (`pins.py`, PLAN §1). JS4 uses no code from the Reallocation Engine or Lectern.

## Language and toolchain

- **Python**, standard library only, with no dependencies to install. Tested on **Python 3.9.6** (`/usr/bin/python3`) and **3.13.5** (`/opt/anaconda3/bin/python3`).
- **macOS**, because the shared-memory lock uses POSIX `fcntl.flock`. Git.
- **Claude Code 2.1.331** (`claude-opus-5-5`) was used only to review the plan once, and to write code and drafts (see `SOURCES.md`). **No step of the agent calls a language model** (`test_no_step_calls_a_model_or_reaches_another_host`).

## Architecture

PLAN.md §2–§3 has the full step tables, the graph and the evidence on each edge.

| Step | What it does | Code |
|---|---|---|
| S0 | Builds memory version 1 **once**, from JS2's pinned 2026-11-10 listings, cross-checked against JS2's state | `build_memory_v1.py` |
| S1 | Loads and checks config, pins, persona and memory (version, snapshot, lock) | `watcher.py` |
| S2 | Fetches the listing: one GET, plus at most one retry after 5 s, never after a 429 | `watcher.py` (requests pass through `pins.check_url` and JS2's policy) |
| S3, S4 | Parse; recount without the parser | `watcher.py` |
| S5 | Diffs against the memory snapshot: new, reappeared, still listed, not listed, and a suspicious-drop flag (FLAG, not BLOCK) | `watcher.py` |
| S6 | Liveness lookups (Anthropic only): a seeded sample of not-listed postings, plus 2 still-listed controls, under a time rule | `watcher.py` |
| S7 | Claims with evidence `{raw sha256, JSON path, span, excerpt}` | `claims.py` |
| S8 | Scores new postings with JS3's filter v1.2 (pinned) | `watcher.py` |
| S9, S10 | Versioned writes to the shared memory and notes: a **stable lock file**, re-read by path, a stale write rejected and rebuilt once, create-only snapshots, an append-only write log | `shared_memory.py` |
| S11 | Summary and report, always written, including on a stop | `watcher.py` |
| S12 | **Independent checks** in a separate process that imports none of the agent's code: trace hashes, recounted summary numbers, claim excerpts against the source, lookups, the memory chain, notes leaks, the two-run diff, and negative claims (check 8) | `s12_checks.py` |

`run_day.py` starts both workers **at the same time** as two processes, so they really do contend for the memory, and then runs S12.

## Commands

Run everything from this folder: `fall-2026/yash-s/js4-plan-evidence-memory/`.

**Running JS4 needs the sibling folders `../js2-loop-tools-diff/` and `../js3-filter-tool-score/` from the course repository** (read in place and pinned), so run it from a checkout of the repository. The Canvas ZIP contains this JS4 folder only.

```bash
# Tests (60). The two CE1 race tests run only with JS4_CONTENTION=1 (held until PREMORTEM.md was committed)
JS4_CONTENTION=1 PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests -v

# Planted wrong versions (13 with JS4_CONTENTION=1; 11 without, because WV7 and WV8 need the race tests)
JS4_CONTENTION=1 PYTHONDONTWRITEBYTECODE=1 python3 wrong_versions.py

# The plan's own checks: graph, producers, reads and writes, budgets
python3 review/check_plan.py

# S0, once. It refuses if memory/ already exists
python3 build_memory_v1.py
python3 checks/verify_memory_v1.py            # independent check of version 1 against JS2

# The two live runs, as run (each makes at most 14 GET requests)
python3 run_day.py --live --run-id day1-2026-12-05 --seed 20261205
python3 run_day.py --live --run-id day2-2026-12-06 --earlier day1-2026-12-05 --seed 20261206

# S12 alone, read-only, on any run (--no-record leaves the write log untouched)
python3 s12_checks.py --run-id day2-2026-12-06 --earlier day1-2026-12-05 --checks-dir <new folder> --no-record

# Demonstrations on copies (never touch runs/ or memory/)
JS4_CONTENTION=1 python3 ce1_evidence.py --out <new folder>                                         # TEST: the CE1 race
python3 day1_demos.py planted   --work <empty scratch folder> --out <new folder>                    # PLANTED
python3 day1_demos.py injection --work <empty scratch folder> --out <new folder>                    # CONSTRUCTED + SEEDED
python3 checks/absence_claims_day1.py                                                               # AUDIT (create-only output)
```

Every evidence folder is create-only, so rerunning a command into an existing folder is refused.

## What ran

| Run | Label | Result | Evidence |
|---|---|---|---|
| Plan review, 2026-11-30 20:31 UTC | real Claude response | 51 findings, 5 counterexamples. **CE1 changed the plan** | `review/` |
| CE1 race, 2026-12-05 22:25 ET | TEST | v1.0's lock **lost an update**; v1.1's **rejected the stale write** and kept both. 20 of 20 repeats | `demo/ce1-race/`, `PREMORTEM.md` (Results) |
| S0: memory version 1 | built from JS2's saved 2026-11-10 data | 1502 postings (677 + 825), 21 of 21 independent checks | `checks/memory-v1-verification.txt` |
| **Day 1**, 2026-12-05 22:36 ET | **LIVE**, 12 GETs | Anthropic: 667 listed, **155 new**, **165 missing**, of which **8 of 8 sampled gave 404**. OpenAI: 884 listed, **247 new**, **188 missing**. S12 passed | `runs/day1-2026-12-05/`, `checks/day1-2026-12-05-RECORD.md` |
| Planted summary error | PLANTED, on a copy | 155 → 99 in the summary; S12 named exactly that one number | `demo/planted-summary-99/` |
| Injection with a paired control | CONSTRUCTED, SEEDED | Same decision and score as the control; the sentence stored as data only | `demo/injection-constructed/` |
| Absence-claim audit | AUDIT of Day 1 | **18** "not stated" claims were wrong (see "Known errors") | `checks/absence-claims-day1.*` |
| Entry A fix | tests, plus a rerun on Day 1's unchanged files | 60 tests; 13 of 13 wrong versions; S12 check 8 on Day 1 found 17 | `checks/absence-fix-2026-12-05/` |
| **Day 2**, 2026-12-06 01:05 ET | **LIVE**, 4 GETs | **0 new, 0 reappeared, 0 missing** on both boards (667 / 884 still listed). S12 passed | `runs/day2-2026-12-06/`, `checks/day2-2026-12-06-RECORD.md` |

**Shared memory across the two days:**
- Postings and notes went from version 1 to version 5.
- **Two real stale writes were rejected.** On each day OpenAI, which makes fewer requests, wrote first. Anthropic was rejected as stale on both stores, rebuilt once on the new version, and wrote the next version. Nothing was lost: version 5 keeps every earlier fact.
- **Fresh is not true:** `anthropic:4989155008` was in memory from 2026-11-10, missing from Day 1's listing, and 404 on lookup.

## Are the two watchers independent?

**Their inputs are; their reasoning is not.**
- They read different boards, served by different applicant-tracking systems with different JSON schemas.
- But they run the **same code**, written by the same author (Claude Code, under my decisions): the same parser, the same claim rules, the same JS3 filter, the same memory code.
- When both agree, that is one implementation applied twice, **not two opinions**. A bug in the shared code fails both the same way. Day 1's absence-claim errors show this: the pay bug hit Anthropic and the remote bug hit OpenAI, but both came from one author's assumptions.
- The independent checker, S12, imports none of the agent's code and re-reads the saved bytes, so it fails differently from the agent. But it was also written by Claude Code. Its independence is in code and input, not in authorship.

## Where each deliverable is

| The brief asks for | Here |
|---|---|
| PLAN.md with the review | `PLAN.md` (v1.1 plus entry A; v1.0 is in commit `9e85a1b3`); `review/` |
| Code and tests | `*.py`, `tests/`, `wrong_versions.py` |
| Tool evidence matrix, and the output of the checks run | `EVIDENCE-MATRIX.md`; `checks/`; `demo/` |
| State-file versions, the stale-write rejection, the two-day diff | `memory/` (v1–v5 and `write-log.jsonl`); `checks/day2-2026-12-06/checks.json` (`two_run_diff`) |
| The premortem, and the failure triggered | `PREMORTEM.md`; `demo/ce1-race/` |
| Sign-off and driver's seat | `SIGNOFF.md` |
| SOURCES, FRICTIONAL | `SOURCES.md`, `FRICTIONAL.md` |

## Known errors and limitations

- **17 confirmed Day 1 claim errors.**
  - 14 Anthropic pay claims said "not stated" for GBP and EUR ranges.
  - 3 OpenAI remote claims said "not stated" where a location field says Remote.
  - **The 18th** ("open to remote (US-East)", only in a description) is **ambiguous**: S12 lists it as unverified, and the corrected rules say "unclear".
  - Day 1's files are not rewritten. The errors are listed in `checks/day1-2026-12-05-KNOWN-ERRORS.md`, and they affected no decision or score.
- **The two live runs were 2.5 hours apart and their listings were byte-identical.** The Day 1 → Day 2 diff is real but all zeros, so it shows the mechanism, not change over time. Real change shows only from 2026-11-10 (JS2's saved data) to Day 1.
- **Entry A's corrected rules did not run on a live new posting**, because Day 2 had none.
- **Missing is not gone.** 157 Anthropic and 188 OpenAI postings are "listing only". OpenAI has no lookup endpoint on the allow-list.
- **A negative claim is never proven.** S12 check 8's "holds" means only that its rules found nothing.
- **The lock works on one machine** with POSIX `flock`. The CE1 race was tested with threads. The live conflicts were between two processes.
- **Decisions and scores** come from JS3's filter and were not re-audited in JS4. Databricks was approved but left out to keep requests low.

## Honesty labels

- **LIVE:** real GET requests, recorded in `trace.jsonl` with the raw bytes saved.
- **SEEDED:** fed a saved response. **PLANTED:** a defect put in on purpose, on a copy. **CONSTRUCTED:** made-up data. **TEST:** constructed data inside a test. **AUDIT:** a read-only re-analysis.
- The persona, **Priya Nair, is fictional** (JS2). No real résumé, contact or transcript is in this folder.
- The agent **never** applies, emails, messages or logs in. It only sends GETs to the three URL patterns in `pins.py`.
