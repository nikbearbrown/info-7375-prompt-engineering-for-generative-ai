# SOURCES — Job-Search Agent 4

**Status: I reviewed Claude's draft on 2026-11-29 and the relevant Chapter 10–12 sections on 2026-12-06; final sign-off is pending.**

## Course and external material

- Assignment: Job-Search Agent 4 — The Plan, the Evidence, and the Memory (Canvas, INFO7375).
- Public board endpoints, read-only and allow-listed in PLAN.md §2: Greenhouse Job Board API (klaviyo, duolingo) and Lever Postings API (patchmypc).
- My JS1–JS3 work in this repository: persona, text helpers, JS2 loop, allow-list and snapshot, JS3 filter v1.
- Course chapters in `nikbearbrown/info-7375-prompt-engineering-for-generative-ai/chapters/`, relevant sections reviewed 2026-12-06: Chapter 10, `10-planning-before-acting.md` (acyclic versus executable order, evidence on edges, refusal paths); Chapter 11, `11-tool-use-and-verification.md` (checks chosen by failure mode, the 42/99 example, evidence matrix); Chapter 12, `12-memory-and-multiple-agents.md` (version conflicts, freshness versus truth, source labels, shared notes and premortem). I do not claim to have read every section or to have read these chapters before the JS4 run.

## What Claude (Claude Code, Opus 5.5, in the Claude desktop app) contributed

The commit history records the revisions below; Claude made no commits. The last column records what I checked in the shared workspace, including limits I found.

| Item | Claude's part | Commit | What I checked or changed |
|---|---|---|---|
| `JS4_PLAN_BRIEF_CLAUDE.md` | A design brief listing the steps, candidate edge conditions, a claim/check table, memory design, four premortem candidates, and the open decisions. It did not supply a counterexample. | `ce59835` | I compared its open decisions with PLAN.md §§10a–11a. The R1 barrier, retry rule, claim scope, and budgets are decisions in the plan, not in the brief. |
| PLAN.md format | A section skeleton with comments, no content | — (chat only) | I used the headings for PLAN.md v1 (`5c89148`) and recorded the decisions there before the JS4 tests and run. |
| First review of PLAN.md | `review_evidence/js4/PLAN_REVIEW_CLAUDE_2026-11-28.md`, dated 2026-11-28: findings R1–R8 and M1–M4, each with a command to reproduce it | `15486db` | I checked the R1 partial-day sequence and the R4 line-splitting case. My verdicts on all findings are in §10a (`c161b57`); R1 changed the plan. |
| Check of §10a/§11a | Confirmed hashes, blobs, sponsor contexts and line-split cases. Found the broken table header and that the first probe pattern missed Klaviyo 8009592003. | — (chat only) | I checked that `c161b57` has the three-column table and `authori[sz]` probe. Commercial “sponsor” hits remain negative examples. |
| Tests | `tests/js4_support.py`, `tests/test_js4_{plan,memory,claims,run}.py`, written from PLAN.md v2 before any `jsmemory` code. The choices PLAN.md left open are listed below. | `fdf1a12`; post-run regression `7c0604d` | I checked the commit order and reran the full suite: 240 passed. The tests-first commit precedes the implementation commit; I added the missing-board regression after the runs. |
| `jsmemory/` | The original implementation, written after `fdf1a12` until those tests passed, without editing them | `9bcd451`; post-run fix `f2f4282` | I inspected the version guard and notes framing. After finding that the summary checker accepted an omitted board, I fixed `jsmemory/summary.py` to compare board sets; 240 tests passed. |
| After-implementation test | `tests/test_js4_after_impl.py`, added because mutant M11 survived | `9bcd451` | I checked that its first-seen test catches M11 in the saved mutant report. M12 still survives and remains a limit. |
| Tools | `tools/check_mutants_js4.py`, `tools/js4_planted_summary.py`, `tools/js4_premortem.py` | `9bcd451` | I checked the saved planted pair (149 accepted, 99 refused) and the premortem report (stale write rejected, then recovered). I did not rerun the live fetch. |
| Run commands | Prepared the commands for day 1, the planted check, the premortem tool, and day 2. | `cd15973` | I checked the saved day-2 trace: three requests, three 200 responses, and `finished`. My checks here read saved artifacts; they are not a new live run. |
| Verification of my runs | An independent recount of the day-2 diff (no `jsmemory` import), the hash chain against `postings.json`, and note versions | — | I recounted IDs from the six raw bodies without importing `jsmemory`: new/gone are 22/47, 6/13, and 0/0. I checked the v1→v4 hash chain, notes 1–4, unchanged hashes on stale rejections, and v4's file hash. |
| EVIDENCE_MATRIX.md, MEMORY_REPORT.md, PREMORTEM.md, README.md | First drafts from the saved run files. Claude corrected its own wrong day-2 probe statement before handing them over. | uncommitted | I reviewed these drafts against the saved outputs. I narrowed the 60 gone claim, identified the missing source label for stored `filter.fate`, and recorded the omitted-board summary check gap. The final sign-off remains open. |
| SIGNOFF.md | Template only, with candidate items to keep or delete | uncommitted | I filled the checked and unchecked entries and the driver's-seat table. Sign-off remains withheld pending the source record, evidence-matrix update, and final package review. |

### Choices Claude made that PLAN.md did not settle

1. A run without `--approve-state-write` ends `incomplete`.
2. Day 1 refuses to run again over an existing baseline (`error`).
3. The watchers run as two threads, so which one hits a stale write is not deterministic. Tests force the order with hooks.
4. The five authorization values, including keeping "supports work authorization" as the employer's words rather than "will sponsor".
5. Text about immigration-team job duties is `unknown`, not a policy.
6. The JS3 filter fate is stored as derived data, not as a checked fact.
7. Each watcher's note lists up to three new titles, so live posting text does reach the notes.
8. The store keeps only the latest version file. This caused the gap in saved versions 1–3.

## What I accepted, modified, or rejected

- **Accepted:** I keep choices 1–5 and 7 as bounded implementation decisions. The no-write and baseline guards give explicit stops; two threads exercise the shared store; the five authorization values preserve the employer's wording and use `unknown` for immigration-team duties; titles in notes remain data under the tested JSONL framing. The watchers share code and are not independent opinions.
- **Modified:** I keep choice 6 only as derived, unchecked filter data. The memory record does not give `filter.fate` its own source path, so I will not count it as a checked posting fact. The original summary checker accepted an omitted board; after the runs I added a failing §11b regression and fixed the checker to compare the summary's board set with the trace's successful boards. The full suite now passes 240 tests.
- **Rejected as sufficient evidence:** Choice 8 kept only the latest state file. The traces and notes show versions 1–3 in a hash chain, but their bytes cannot be re-read. I report that gap in MEMORY_REPORT.md and will put it under Not checked in SIGNOFF.md; a later run cannot restore the missing files.
