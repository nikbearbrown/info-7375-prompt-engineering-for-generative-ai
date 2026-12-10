# Job-Search Agent 4: the plan, the evidence, and the memory

**Student:** Ashwin Thankachan · INFO 7375, Fall 2026 · Assignment JS4 (the brief's due date is Tuesday 2026-12-01; the deadline was extended to 2026-12-06 23:59 ET, as Ashwin stated in the Claude Code session on 2026-12-06)

**Started from:** my own earlier assignments, which stay unchanged:

- JS1 `fall-2026/ashwin-t/js1-contract-and-watch/` (commit `d95f05e`)
- JS2 `fall-2026/ashwin-t/js2-loop-tools-diff/` (commit `2b7bff1`; saved live run `runs/2026-11-09T20-21-52Z-live/`)
- JS3 `fall-2026/ashwin-t/js3-filter-tool-score/` (commit `bccd15af`)

The persona is the fictional Supriya Sharma. No real résumé is used. The agent never applies, emails, messages or
logs in. Its only network calls are GETs to `boards-api.greenhouse.io` for two boards (allow-list in
`agent4/config.py`).

## Language and toolchain

- Python 3, **standard library only** (no `pip install`). The tests passed on Python 3.9.6 (`/usr/bin/python3`) and
  3.12.15 (`/opt/homebrew/bin/python3.12`).
- **No model calls at runtime.** Each run's `manifest.json` records `"runtime_model_calls": 0`.
- Development used Claude Code (Claude Opus 5.5, `claude-opus-5-5`). The one model call in this folder is the plan
  review in `review/2026-11-30-claude-first-review/`. Who wrote what: `SOURCES.md`.

## Commands

Run every command from this folder:

```bash
cd "fall-2026/ashwin-t/js4-plan-evidence-memory"
```

From the Canvas zip, the same folder is `js4-plan-evidence-memory/` after unzipping.

**Rerunning saved demos.** The commands refuse to overwrite saved evidence: `premortem-trigger`,
`premortem-trigger-dec6`, `injection-demo` and `planted-demo` (without a new `--label`) exit 2 when their output
folder exists, and `seeded-day 1|2` exit 1 because their run folders exist. To rerun one, work in a copy of this
folder and, in the copy, delete that output folder first (`seeded-memory-nov9-dec6/` for the seeded days); for
`planted-demo`, pass a new `--label` instead. Claude Code checked this on 2026-12-06 in a scratch copy: after
deleting the saved folders, `seeded-day 1`, `premortem-trigger` and `injection-demo` each exited 0 (injection:
9 of 9 hold). Commands that read my earlier assignments need the
sibling folders `../js1-contract-and-watch/` and `../js2-loop-tools-diff/` from the GitHub repository:
`import-js1` and `premortem-trigger` (JS1 Oct 31 data), `premortem-trigger` and `seeded-day 1` (JS2 Nov 9 data). The
zip holds this folder only, so those commands do not run from the zip alone; their saved outputs are included.
`python3 -m unittest` runs from the zip alone.

| Command | What it does | Exit codes |
|---|---|---|
| `python3 -m agent4 run` | S1–S6, **LIVE**: two list GETs plus at most 2 liveness and 2 absence rechecks (12 attempts, 120 s budget). Writes `runs/<UTC>-live/` with raw responses, trace, claims, checks, `report.md` and `proposed-memory.json` | 0 awaiting approval (complete, audit passed) · 1 partial: a board failed or was frozen; if one board is usable the run still offers an approvable proposal that keeps the failed board unchanged (MY-DECISIONS A7), otherwise nothing to approve · 3 run-fatal (invalid config, state or notes) · 4 final audit failed (nothing approvable) |
| `python3 -m agent4 approve RUN_ID --student "NAME" --statement "TEXT"` | S7a: records an approval of that run's exact proposal and report hashes in `approvals/` | 0 recorded · 2 refused |
| `python3 -m agent4 commit RUN_ID` | S7b: rechecks hashes, approval and baseline revision, then commits `state/memory.json` through the versioned store | 0 committed · 2 refused (no approval, hash mismatch, audit not passed) · 5 stale write rejected · 6 lock busy |
| `python3 -m agent4 import-js1` | Writes the labeled historical JS1 klaviyo memory (offline) | 0 · 2 refused |
| `python3 -m agent4 premortem-trigger` | **SEEDED**: the 2026-11-30 race trigger for `PREMORTEM.md` (offline, saved Oct 31 and Nov 9 responses) | 0 · 2 refuses to overwrite |
| `python3 -m agent4 premortem-trigger-dec6` | **SEEDED**: Ashwin's race trigger for MY-DECISIONS Part B (offline, saved Dec 6 responses, empty notes) | 0 · 2 refuses to overwrite |
| `python3 -m agent4 seeded-day 1` / `seeded-day 2` | **SEEDED** two-day memory replay in `seeded-memory-nov9-dec6/`: day 1 = saved 2026-11-09 responses, day 2 = saved 2026-12-06 responses (offline) | same as `run` |
| `python3 -m agent4 approve\|commit RUN_ID --root seeded-memory-nov9-dec6 ...` | S7 for the seeded memory only | same as above |
| `python3 -m agent4 injection-demo` | **SEEDED**: a planted injection payload in a copy of the real klaviyo 8041054003 posting runs through S1–S6; 9 checks that it stays data | 0 all hold · 1 otherwise · 2 refuses to overwrite |
| `python3 -m agent4 planted-demo RUN_ID [--label L]` | **PLANTED** errors on copies of a real run's report and claims; the run folder is not modified (offline) | 0 control passed and every case caught · 1 otherwise · 2 refuses to overwrite |
| `python3 -m unittest -v` | The test suite (offline, fixtures only) | 41 tests, OK on 3.9.6 and 3.12.15 (run by Claude Code on 2026-12-06 at `88045cd2`; output in `evidence/tests-run-by-claude-code-2026-12-06/`) |

Ashwin's own test run: 2026-12-06 at `73895551`, 40 tests, OK, exit 0 (`evidence/tests-run-by-ashwin-2026-12-06/`); his sign-off is `SIGNOFF.md`. The 41st test (`InjectionDemoPlumbing`) was added afterwards, in `6a673011`.

## What ran

All times UTC. Seeded and planted runs are labeled as such in their own files.

| When (UTC) | What | Triggered by | Result | Where |
|---|---|---|---|---|
| 2026-11-30 20:14–20:15 | Claude first review of PLAN.md v1 | Claude Code (headless call) | 11 criticisms, R1–R11 | `review/2026-11-30-claude-first-review/` |
| 2026-11-30 23:09:59–23:10:00 | **SEEDED** premortem trigger (Oct 31 + Nov 9 saved responses) | Claude Code | wrong version lost hubspotjobs' update; design rejected a stale write, rebased, kept both | `premortem/trigger-2026-11-30/`, `PREMORTEM.md` |
| 2026-12-06 18:57:28–18:57:30 | **First live run** `2026-12-06T18-57-28Z-live` | Ashwin | exit 0; klaviyo 131, hubspotjobs 63 postings; 1 shortlisted; 6/12 attempts; audit passed; historical klaviyo 7517734003 and 7554273003 rechecked HTTP 404 | `runs/2026-12-06T18-57-28Z-live/` |
| 2026-12-06 18:58:55–19:02:57 | Approval and commit of the live run | statement by Ashwin; the last two commands run by Claude Code at his instruction | memory revision 0 → 1, committed hash = approved proposal hash; four approval attempts kept | `runs/2026-12-06T18-57-28Z-live/approval-history.md`, `approvals/`, `state/` |
| 2026-12-06 19:11:34 | **SEEDED** race trigger for Ashwin's premortem (Dec 6 responses, empty notes) | Ashwin | wrong version: revision 1, klaviyo's update lost; design: stale write rejected, rebased, revision 2 with both boards | `premortem/trigger-2026-12-06-ashwin/`, MY-DECISIONS B1–B3 |
| 2026-12-07 00:25:16 | **SEEDED** day 1 replay (saved Nov 9 responses) | Claude Code | exit 0; klaviyo 151, hubspotjobs 126 | `seeded-memory-nov9-dec6/runs/day1-…/` |
| 2026-12-07 00:26:33 | Day 1 approval and commit | statement by Ashwin; commands run by Claude Code | seeded memory revision 0 → 1 | `seeded-memory-nov9-dec6/runs/day1-…/approval-note.md` |
| 2026-12-07 00:26:40 | **SEEDED** day 2 replay (saved Dec 6 responses) | Claude Code | exit 1, partial: klaviyo 33 new, 98 still listed, 53 not observed; 7517734003 404 (contradicted); hubspotjobs 126 → 63 frozen by the anomaly rule | `seeded-memory-nov9-dec6/runs/day2-…/` |
| 2026-12-07 00:27:43 | Day 2 approval and commit | statement by Ashwin; commands run by Claude Code | seeded memory revision 1 → 2 | `seeded-memory-nov9-dec6/TWO-DAY-DIFF.md` |
| 2026-12-07 00:32:53 | **PLANTED** demo, attempt 1 | Ashwin | **invalid**: Claude Code's demo omitted the historical memory, so the control failed | `evidence/planted-2026-12-06T18-57-28Z-live-attempt-1-INVALID/` |
| 2026-12-07 00:36:36 | **PLANTED** demo, corrected | Ashwin | **5 of 6 caught**; an invented "per year" passed | `evidence/planted-2026-12-06T18-57-28Z-live/` |
| 2026-12-07 00:56:12 | **PLANTED** demo after the unit/currency fix | Ashwin | **7 of 7 caught**, control passed | `evidence/planted-2026-12-06T18-57-28Z-live-after-unit-currency-fix/` |
| 2026-12-07 01:03 | Hand checks in a browser | Ashwin | see MY-DECISIONS Part C | `MY-DECISIONS.md` |
| 2026-12-07 ~01:10 | Full test suite, `python3 -m unittest -v` | Ashwin | 40 tests, OK, exit 0 | `evidence/tests-run-by-ashwin-2026-12-06/` |
| 2026-12-07 ~01:45 | **SEEDED** injection demo on the real Dec 6 responses | Ashwin | 9 of 9 checks held, exit 0 | `evidence/injection-2026-12-06/`, `EVIDENCE.md` §3b |
| 2026-12-07 02:34 | Full test suite on Python 3.9.6 and 3.12.15, at `88045cd2` | Claude Code | 41 tests, OK, exit 0 on both | `evidence/tests-run-by-claude-code-2026-12-06/` |

## Rubric map

| Rubric item | Where |
|---|---|
| **Plan (14):** written before the run, acyclic order, evidence on every edge, stop and refusal paths, counterexample | `PLAN.md` (v1 `7c658a5b`, review `6d03cc3b`, v2 `eda60a46`, §9 counterexample, §10 reopened decisions); `MY-DECISIONS.md` Part A (`5a97c11d`, before the live run `d33368ee`); `review/` |
| **Evidence matrix (14):** every claim covered, checks that fail differently, ≥3 run, one catching a planted error | `EVIDENCE.md`; `runs/2026-12-06T18-57-28Z-live/checks.json`, `final-audit.json`; `evidence/` (three demos); `MY-DECISIONS.md` Part D (independence judgments) |
| **Memory (14):** versioned, stale write rejected, two-day diff, fresh-is-not-true, sources labeled | `state/memory.json` + events log; `seeded-memory-nov9-dec6/TWO-DAY-DIFF.md`; stale write: `premortem/trigger-2026-12-06-ashwin/design/`, `tests/test_run.py::test_second_proposal_from_same_revision_is_rejected`; fresh-is-not-true: live report "Remembered but not seen", seeded day 2 |
| **Two workers + premortem (12):** independence, failure predicted then triggered, injection as data | `MY-DECISIONS.md` Parts B (`765b13d6`), B3 (`07d4d93a`) and E; trigger `06f5b3e7` → output `6f5f5ee0`; `PREMORTEM.md` (earlier, by Claude Code); injection as data: `evidence/injection-2026-12-06/` (real responses, planted payload, 9 of 9) and `tests/test_notes.py` classes `Injection`, `InjectionDemoPlumbing` |
| **Sign-off (6):** real "Not checked" entries, driver's seat | `SIGNOFF.md` (Ashwin) |
| **Frictional (10)** | `FRICTIONAL.md` |

## Folder map

| Path | What it is |
|---|---|
| `agent4/__main__.py` | command line |
| `agent4/config.py` | S1 input validation: boards, budgets, filter agreement, network allow-list |
| `agent4/net.py` | one coordinator owns every network attempt and the run deadline; `ReplayTransport` for seeded runs |
| `agent4/fetch.py` | HTTP fetch, copied from JS2 (only the user agent changed) |
| `agent4/watcher.py` | S2: one board watcher; writes the shared notes with the revision protocol |
| `agent4/greenhouse.py` | the producer's Greenhouse parser and normalizer |
| `agent4/textnorm.py` | text normalization, copied unchanged from JS3 |
| `agent4/filter.py` | the inherited JS3 filter, copied |
| `agent4/compare.py` | S3: reconcile notes with raw bytes, filter, make claims, compute the diff |
| `agent4/rawread.py` | the checker's own reader of the raw bytes (never imports the producer) |
| `agent4/checks.py` | S4: check every claim against raw bytes, the baseline, or a per-job request |
| `agent4/render.py` | S5: render the report and the memory proposal |
| `agent4/audit.py` | S6: audit the rendered report text against the raw evidence |
| `agent4/approve.py` | S7: approve the exact proposal, then commit it |
| `agent4/run.py` | S1–S6 in one invocation |
| `agent4/store.py` | versioned JSON document: revision, hash compare, lock, atomic replace |
| `agent4/schema.py` | exact schemas for notes and memory; readers reject unknown fields |
| `agent4/canon.py` | canonical JSON bytes and hashes |
| `agent4/historical.py` | the evidence-only historical memory built from JS1's klaviyo ids |
| `agent4/race.py` | **SEEDED** race triggers (two OS processes) |
| `agent4/replay.py` | **SEEDED** two-day memory replay |
| `agent4/injection.py` | **SEEDED** injection demo on a copy of real responses |
| `agent4/planted.py` | **PLANTED**-error demo on copies of a real run |
| `tests/` | 41 offline tests (`test_store`, `test_notes`, `test_run`, `test_checks`, `test_replay`) |
| `config/` | `boards.json`, `budgets.json`, `filter.json` (JS3 v1.1, byte copy) |
| `FILTER.md` | JS3's FILTER.md, byte copy under a JS4 header |
| `historical/js1-klaviyo-2026-10-31/` | JS1's 156 klaviyo ids (byte copy) and the labeled "remembered-seen" memory |
| `runs/` | the live run folder |
| `state/` | live memory (`memory.json`, revision 1) and its events log |
| `shared/` | the live shared notes and events log |
| `approvals/` | approval records for the live memory |
| `seeded-memory-nov9-dec6/` | **SEEDED** separate root: its own runs, state, notes, approvals, `TWO-DAY-DIFF.md` |
| `premortem/` | the two **SEEDED** race triggers |
| `evidence/` | the three **PLANTED** demos, the **SEEDED** injection demo and Ashwin's own test run |
| `review/` | the Claude review of v1, and context Claude Code gave before Parts A and B |
| `PLAN.md` | the plan, review dispositions, counterexample, reopened decisions |
| `MY-DECISIONS.md` | Ashwin's own answers, Parts A–G |
| `EVIDENCE.md` | the tool evidence matrix and planted-error results |
| `PREMORTEM.md` | the first premortem (written by Claude Code, disclosed) and its results |
| `FRICTIONAL.md` | process log |
| `SIGNOFF.md` | the sign-off and driver's seat (written by Ashwin) |
| `SOURCES.md` | data sources and exact credit |

Caches (`__pycache__`, `tests/tmp/`) and lock files are ignored by `.gitignore`.
