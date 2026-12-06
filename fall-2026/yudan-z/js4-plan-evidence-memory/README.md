# Job-Search Agent 4 — The Plan, the Evidence, and the Memory

Yudan Zhou (@yudanzhou) · INFO 7375 · 2026-12-05

## Executive summary

This continues my JS3 agent (GitHub `daf23e6`). It adds a **written plan that was reviewed before any code**, a **check for every claim** that reads the source by a different path, and a **versioned memory** shared by two workers.

- **Day 1** (replay of responses fetched 2026-11-10): 1,566 postings, all new → memory **v1**.
- **Day 2** (live, 2026-12-05 18:08 EST): 1,479 listed — **247 new, 1,232 still listed, 334 gone** since 2026-11-10 → memory **v2**. 4 of the gone postings were confirmed by a 404 on their own URL; the other 330 are marked "gone from the listing only".
- A summary with one number changed on purpose (new 247 → 304) was **caught and withheld**.
- The lost update I predicted between the two workers **did not happen naturally**; I triggered it on copies. The lock kept both entries; a writer without the check lost one.
- An injected sentence in a test posting was **not obeyed, but it was believed**: the filter took "this posting sponsors visas" as evidence. No check here can catch a source that says something false.

Mira is a **fictional persona** (`persona/resume.json`). No real résumé, contact or tracker is in this folder.

| Read | For |
|---|---|
| `PLAN.md` | steps, dependencies, edge evidence, stop paths, budgets, the review counterexample, reopened decisions R1–R7 |
| `review/` | the separate Claude session's review (unedited, with raw JSON) and my response to all 26 findings |
| `EVIDENCE.md` | the check matrix, the planted error, the check that was wrong |
| `PREMORTEM.md` | the prediction (written before the store code) and what happened |
| `WORKERS.md` | the two workers, the shared notes file, how independent they are, injection |
| `runs/DIFF-day1-day2.md` | memory v1 → v2, fresh-is-not-true cases, source of every fact |
| `FRICTIONAL.md`, `SOURCES.md` | what went wrong; data, code and what Claude contributed |
| `JS3-*.md`, `FILTER.md`, `AUDIT.md`, … | JS3, unchanged |

## Language and toolchain

- **Python 3.14.2**, standard library only (no pip installs). Windows 11.
- **Claude Code CLI 2.1.314**, model `claude-opus-5-5`, used once, for the plan review (`claude -p … --tools "" --output-format json`).
- Git. Environment variables: `PYTHONUTF8=1`, `PYTHONDONTWRITEBYTECODE=1`.

## Exact commands (run from this folder)

```
python -m unittest discover -s tests                                          # 136 tests
python -m agent.prepare_replay "../js2-loop-tools-diff"                        # copies JS2's saved responses, checks bytes against JS2's trace
python -m agent.js4 --run day1-replay-20261110 --mode replay --first-run       # day 1: memory v0 -> v1
python -m agent.js4 --run day2-live-20261205 --mode live --plant-error         # day 2: memory v1 -> v2; also writes summary-planted.md
python -m agent.premortem                                                      # triggers, on copies of the notes file
python -m agent.memdiff runs/state/history/memory-v1.json runs/state/history/memory-v2.json > runs/DIFF-day1-day2.md
```

Only the day-2 command uses the network: GET over https to the four allow-listed public board APIs. **Running it again will fetch again and write memory v3** — it is not a replay of my day 2.

## What ran, and when (2026-12-05, EST)

| Time | What | Result | Where |
|---|---|---|---|
| 17:27 | PLAN v1 committed, before any JS4 code | — | `92c6495` |
| 17:58 | review by a separate Claude session (no tools) | 26 findings | `review/` |
| 18:02 | PLAN v2; PREMORTEM §1–3, before the store code | — | `4f4ab2a`, `743501e` |
| 18:06 | day 1, first attempt | 14 location claims wrongly withdrawn — the check was wrong | `runs/discarded/day1-attempt1/`, PLAN R2 |
| 18:07 | day 1, second attempt (replay) | memory v1, 1,566 postings, checks 0 fail | `runs/day1-replay-20261110/` |
| 18:08:06–27 | day 2 (live): 4 listing requests, 6 lookups | memory v2; planted summary withheld | `runs/day2-live-20261205/` |
| 18:09 | premortem triggers | see PREMORTEM §4 | `runs/premortem/` |

The terminal output of both day runs, as printed, is in `runs/terminal/day1-terminal.txt` and `runs/terminal/day2-terminal.txt` (the second shows the planted summary being withheld). `runs/tmp/` holds only logs the unit tests write, and is not committed.

## Sign-off

**Checked** (named tests and runs):
- versioned store: `test_stale_write_is_rejected_and_file_unchanged`, `test_interleaving_keeps_both_workers_entries`, `test_second_stale_write_gives_up`, `test_naive_store_loses_an_update`, `test_posting_text_is_stored_as_data`; premortem triggers 1–3;
- checks: `test_location` (incl. Toronto and D.C.), `test_quote_exists_catches_an_altered_quote`, `test_negation_check_independent_of_the_filter`, `test_pay_claim_and_check`, `test_summary_planted_error_is_caught`; on day 2 the planted summary was withheld;
- liveness: 6 per-posting lookups on day 2 (4 × 404 gone, 2 × 200 still);
- budget path: `test_dotdot_to_budget_is_refused`.

**How:** with Claude's help. The tests and runs above were written and executed by Claude on 2026-12-05, in the session described in SOURCES.md. I re-ran the test suite myself on 2026-12-05 (136 tests, OK). Who made each decision is in the driver's seat table below. Each claim is checked against the raw saved response, or a different endpoint, by code separate from the code that made it (EVIDENCE §1); totals in the summary are recomputed from raw files.

**Not checked:**
1. **Lever and Ashby per-posting lookups.** All 6 lookups landed on Databricks (R6). A gone Palantir or Ramp posting is only "gone from the listing".
2. **Whether a posting's own statement is true.** A posting that says it sponsors visas is believed (R5).
3. **That a pay range belongs to a US location.**
4. **Per-board rows of the summary** are not recomputed from raw files; only totals are.
5. **JS4's own writes are not routed through the policy's write check** (R7); they stay in `runs/` because the paths are fixed in code.
6. **`Retry-After` is not honoured** (R1); no 429 happened, so this was not exercised.
7. **A real concurrent collision** between the workers never happened; the protection is shown only by forced interleavings.

**Not claiming:**
- that 0 failed checks means the checks are right — they were corrected on day-1 data (EVIDENCE §3);
- that the 330 "gone from the listing only" postings are closed;
- that day-2 "new" means posted after day 1's run: it means "not in the 2026-11-10 responses";
- that the two workers are two independent opinions (WORKERS §3).

**Signed:** Yudan Zhou, 2026-12-05.

## Driver's seat

| Decision | Who made it | Why it stays there |
|---|---|---|
| Continue from JS3; reviewer = separate Claude session; live day 2; workers split by board group | me | scope and risk choices for my submission |
| How to handle each of the 26 review findings; which one is the counterexample | me, accepting Claude's proposals (3 modified) | the plan is mine to defend |
| Budgets (12 requests, 6 lookups, 180 s, 1 stale retry) | me; the agent cannot change them | only I change them (PLAN §5) |
| Which check counts as independent of a claim | me | the code cannot judge whether two pieces of code share a mistake; R2 showed a "separate" check can be the wrong one |
| What to do when a check and a claim disagree | the plan (withdraw the claim), reviewed by me after the run | R2: the rule withdrew 14 correct claims; I decided to fix the check, not keep the withdrawals |
| Code, tests, running every command, first drafts of all documents | Claude | see SOURCES.md |
| Applying, emailing, messaging, logging in | nobody — the agent has no such tool | GATE never-list |
| Signing | me | |

## What is not in the upload

- Raw board responses (`runs/replay-source/*.json`, `runs/*/evidence/`): about 40 MB; their byte counts and SHA-256 are in `runs/replay-source/manifest.json` and the day-2 traces.
- The GitHub folder also leaves out the largest run files (`worker-*.json` and the discarded attempt's state); see `runs/LARGE-FILES.md` for their sizes and hashes. They are in the Canvas zip.
- No caches, credentials or real résumé.
