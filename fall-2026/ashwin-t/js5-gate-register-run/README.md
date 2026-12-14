# Job-Search Agent 5: the gate, the register, and the supervised run

**Student:** Ashwin Thankachan · INFO 7375, Fall 2026 · Assignment JS5 (due Sunday 2026-12-13 23:59 ET)

A read-only job watch for the fictional persona Supriya Sharma. It collects two public Greenhouse boards, proposes a
shortlist, and releases it only through an approval gate: my yes, bound to a fingerprint of the exact proposal,
within 30 minutes, followed by a live recheck. It never applies, emails, messages or logs in.

## Read first

| Rubric item | Read | Whose words |
|---|---|---|
| **Gate (14)** | [APPROVAL.md](APPROVAL.md) (rules, written before the code) → [agent5/gate.py](agent5/gate.py) → [approvals/gate-log.jsonl](approvals/gate-log.jsonl) → skip rate: [eval/RESULT.md](eval/RESULT.md) (v1), [RESULT-v2.md](eval/RESULT-v2.md), [RESULT-v3.md](eval/RESULT-v3.md), my findings [eval/MY-FINDINGS.md](eval/MY-FINDINGS.md) → one posting changed: [change demo](evidence/fingerprint-change-8041054003-2026-12-13T19-25-20Z/change-result.json) | rules, labels, findings: mine |
| **Register (10)** | [REGISTER.md](REGISTER.md) (version 2 on top, version 1 kept) | mine |
| **Controlled failure (12)** | [CONTROLLED-FAILURE.md](CONTROLLED-FAILURE.md): prediction → SIMULATED trigger → caught → recovery → my review | prediction and review: mine |
| **Claims, packet, audit (12)** | [claims/CHECK.md](claims/CHECK.md) → [packet/README.md](packet/README.md) (10 documents) → [packet/audit-note.md](packet/audit-note.md) (predictions, review, rulings, corrections, Gap Account) | predictions, rulings, Gap Account: mine |
| **Decision and transfer (6)** | [packet/transfer-reflection.md](packet/transfer-reflection.md): **Narrow** | mine |
| **Sign-off (6)** | [SIGNOFF.md](SIGNOFF.md) | mine |
| **Frictional (10)** | [FRICTIONAL.md](FRICTIONAL.md) | mine |
| Credit | [SOURCES.md](SOURCES.md) | Claude Code |

## Starting point

My JS4 agent (`../js4-plan-evidence-memory/` at `f0f08dda`, unchanged), copied to `agent5/` on 2026-12-10
(`8c3f3c5a`). JS4's seeded demos stay in JS4. JS5's memory **starts from JS4's committed memory of the real
2026-12-06 live run** (revision 1; [state/PROVENANCE.md](state/PROVENANCE.md)), so the earlier collection day is
Dec 6 and the JS5 collection day is Dec 13. (An earlier version of this README said JS5 started with empty memory;
that was wrong, review finding F15.)

## Language and toolchain

- Python 3, **standard library only**. Tests pass on Python 3.9.6 (`/usr/bin/python3`) and 3.12.
- **No model calls at runtime** (`"runtime_model_calls": 0` in each run manifest). Network: GETs to
  `boards-api.greenhouse.io` only, for the boards in `config/boards.json` (allow-list in `agent5/config.py`).
- Development used Claude Code (Claude Opus 5.5). The review used one headless Claude call. Who wrote what: [SOURCES.md](SOURCES.md).

## Commands

Run from this folder (`cd fall-2026/ashwin-t/js5-gate-register-run`; from the zip, `cd js5-gate-register-run`).

| Command | What it does | Exit codes |
|---|---|---|
| `python3 -m agent5 run` | **LIVE** collection, checks and audit (JS4's S1–S6); writes `runs/<UTC>-live/` | 0 awaiting approval · 1 partial · 3 run-fatal · 4 audit failed |
| `python3 -m agent5 gate show RUN_ID` | build and fingerprint the proposal; starts the 30-minute window | 0 shown · 2 nothing to approve · 3 not yet · 4 out of scope |
| `python3 -m agent5 gate approve RUN_ID` | record a yes to that exact fingerprint, typed by the person at an interactive terminal: name, the fingerprint's first 12 characters, a statement, APPROVE; refuses without a terminal. (Until `b64f0c50` it took `--approver/--fingerprint/--statement` flags; the two earlier approvals used them, typed by Claude Code.) | 0 approved · 2 refused · 3 not yet · 4 out of scope |
| `python3 -m agent5 gate release RUN_ID` | **LIVE** per-job recheck of each approvable posting, then release | 0 released · 2 refused · 3 not yet |
| `python3 -m agent5 failure-trigger RUN_ID` | **SIMULATED** 404 at the pre-release check, in a copy | 0 caught · 1 not caught · 2 refused |
| `python3 -m agent5 change-demo RUN_ID` | **PLANTED** pay change in one posting, in a copy | 0 old yes refused · 1 not · 2 refused |
| `python3 -m agent5 eval RUN_ID` / `eval2` / `eval3` | evaluation v1 / v2 / v3 against my blind labels (offline); each refuses to overwrite its own result | 0 · 2 refused |
| `python3 -m agent5 eval4` | evaluation v4: my blind labels on postings I chose (`eval/v4/`), offline; refuses without labels or over a saved result | 0 · 2 refused |
| `python3 -m agent5 attention-demo RUN_ID` | **PLANTED** queue of nine kept postings, in a copy: five reviewed, the rest deferred (A6) | 0 as expected · 1 not · 2 refused |
| `python3 -m agent5 skip-split RUN_ID` | filter skips and gate skips counted apart, plus the gate's content rules swept over every posting (offline); writes `evidence/skip-split-<run>.*` once | 0 · 2 refused |
| `python3 -m agent5 claimcheck` | check every claim against its record, and every relative link | 0 all hold · 1 otherwise |
| `python3 -m unittest -v` | the test suite (offline, fixtures only) | 92 tests (Ashwin's own runs: 73 at `6fa98d85`, 75 at `e351de9f`, 85 at `907231c5`, 86 at `03cade4e`, 92 at `b908de36`) |

Saved runs cannot be repeated in place: `gate approve` on the saved runs now refuses (their 30-minute windows
expired), and `eval`, `eval2`, `eval3` refuse because their results exist. To rerun, work in a copy and delete the
result first. Rerunning `eval` (v1) in a copy uses today's fixed gate, so it does not reproduce the saved v1 numbers
(Claude Code checked this in a scratch copy: P2 is now refused); the saved v1 records the code at `c694e370`.

## What ran (2026-12-13, UTC)

| When | What | Who ran it | Result | Record |
|---|---|---|---|---|
| 18:56:41 | **LIVE** collection (first JS5 run) | Ashwin | exit 0; klaviyo 126, hubspotjobs 51; 1 kept of 177 | `runs/2026-12-13T18-56-41Z-live/` |
| before 19:08:35 (commit `c694e370`) | evaluation v1 | Claude Code (subagent) | 11/14 skipped; disagreements P1, P2, E6 | `eval/RESULT.md` |
| 19:09:17 | gate show | Ashwin | `3236ffbc…`, approvable | `approvals/gate-log.jsonl` |
| 19:13:11 | gate approve (old flag form) | Claude Code, at my instruction, my statement | approved | same |
| 19:13:34 | **SIMULATED** 404 trigger | Ashwin | caught; release blocked | `failure/…/trigger-result.json` |
| 19:14:09 | **LIVE** recovery collection | Ashwin | exit 0; same counts | `runs/2026-12-13T19-14-09Z-live/` |
| 19:20:04, 19:20:14 | gate show (twice) | Ashwin | `fc3984e4…` | `approvals/gate-log.jsonl` |
| 19:20:56 | gate approve (old flag form) | Claude Code, at my instruction, my statement | approved | same |
| 19:21:31 | gate release (**LIVE** recheck) | Ashwin | HTTP 200, unchanged; 1 posting released | `runs/2026-12-13T19-14-09Z-live/released-shortlist.md` |
| 19:24:59–19:28:26 | Claude review of the folder at `11ab4839` | Claude Code started it | 15 findings | `review/2026-12-13-claude-review/` |
| 19:25:20 | **PLANTED** change demo | Claude Code | old yes refused at approve and release | `evidence/fingerprint-change-…/` |
| 19:48 | evaluation v2 (after fixes F1–F9) | Claude Code | judged 9/12 skipped; P2 now refused | `eval/RESULT-v2.md` |
| 19:51 | evaluation v3 (my R5 decision) | Claude Code | P1 now deferred | `eval/RESULT-v3.md` |
| 21:04:59 | full test suite at `6fa98d85` | Ashwin | 73 tests OK, exit 0 | `evidence/tests-run-by-ashwin-2026-12-13/output.txt` |
| 22:02:28 | full test suite at `e351de9f` | Ashwin | 75 tests OK, exit 0 | `evidence/tests-run-by-ashwin-2026-12-13-final/output.txt` |
| 22:14:58 | `gate approve` from Claude Code's own shell, after the interactive-only change (`b64f0c50`) | Claude Code | refused: no terminal; logged | `evidence/claude-code-cannot-approve-2026-12-13T22-14-58Z/output.txt` |
| 22:16:23 | **PLANTED** attention-budget demo | Claude Code | 9 kept, 5 reviewed, 4 deferred; real run unchanged | `evidence/attention-overflow-8-2026-12-13T22-16-23Z/` |
| 22:20:40 | **LIVE** collection | Ashwin, in his own terminal | exit 0; klaviyo 126, hubspotjobs 51; 1 kept of 177 | `runs/2026-12-13T22-20-40Z-live/` |
| 22:21:18 | gate show | Ashwin | `be88c1b7…`, approvable; expires 22:51:18 | `approvals/gate-log.jsonl` |
| 22:22:55, 23:00:34, 23:01:17 | gate approve (interactive) | Ashwin | refused: 10 of 12 prefix characters; name "Ashwin Sunil Thankachan"; expired. Nothing approved | same |
| 23:01:39 | **LIVE** collection | Ashwin | exit 0; same counts; 1 kept of 177 | `runs/2026-12-13T23-01-39Z-live/` |
| 23:03:22 | gate show | Ashwin | `d43c88be…`, approvable | `approvals/gate-log.jsonl` |
| 23:05:41 | gate approve, **typed by Ashwin** at an interactive terminal (`/dev/ttys000`), 125.8 s from prompt to APPROVE | Ashwin | approved | same |
| 23:05:59 | gate release (**LIVE** recheck) | Ashwin | unchanged; 1 posting released | `runs/2026-12-13T23-01-39Z-live/released-shortlist.md` |
| 23:16:01 | full test suite at `907231c5` | Ashwin | 85 tests OK, exit 0 | `evidence/tests-run-by-ashwin-2026-12-13-final-2/output.txt` |
| 23:22:08 | full test suite at `03cade4e` | Ashwin | 86 tests OK, exit 0 | `evidence/tests-run-by-ashwin-2026-12-13-final-3/output.txt` |
| 23:46:15 | full test suite at `b908de36` | Ashwin | 92 tests OK, exit 0 | `evidence/tests-run-by-ashwin-2026-12-13-final-4/output.txt` |
| 19:55:32 ET | full test suite at `808a9305` | Ashwin | 92 tests OK, exit 0 | `evidence/tests-run-by-ashwin-2026-12-13-final-5/output.txt` |
| commit `b76eeae4`, then `ab9b0016` | evaluation v4: my 10 blind labels committed, then run | labels: Ashwin; run: Claude Code | agent skipped 10/10; agreement 9/10; disagreement #45 | `eval/v4/RESULT-v4.md` |
| 00:51:07Z Dec 14 (19:51 ET Dec 13) | **LIVE** collection, gate show, gate approve: the REAL date-boundary failure (prediction committed first, `c318ebd8`) | Ashwin, in his own terminal | exit 0, attempts 6/15; show and approve **escalated** (A1: collected 2026-12-14 UTC); nothing approved or released | `CONTROLLED-FAILURE.md`, `runs/2026-12-14T00-51-07Z-live/`, `approvals/gate-log.jsonl` |
| commit `6ccef853`; the two later runs after Ashwin's | skip split on all four live runs | Claude Code | filter skipped 176/177, gate 0; gate content rules match 0/177 | `evidence/skip-split-*.md` |

Also: at about 19:19 Claude Code ran `gate show RUN_ID` (a placeholder) once to test a fix; the "not yet" line it
appended to the uncommitted gate log was removed before commit `7ef88450` (disclosed in that commit message).

## Known gaps (not shown by this folder)

- The gate's scope date is compared in UTC and states no timezone: a run after 19:00 ET on December 13 is escalated as out of scope (the real date-boundary failure in `CONTROLLED-FAILURE.md`); not changed.
- A real posting changing between approval and release was not observed (F10); only a PLANTED change.
- Approvals are not authenticated; the gate checks a name (F12).
- P4 (an implausible salary) is still kept; E6 ("Software Engineer II") is still skipped ([eval/RESULT-v3.md](eval/RESULT-v3.md)).
- Sponsorship for the released posting is unknown; nobody was contacted.
- Reviews: the Claude review at `11ab4839` (saved in `review/`) and an independent tool-assisted verification at
  `56f280f9` ([its report as relayed](review/2026-12-13-independent-verification/report.md); see [SOURCES.md](SOURCES.md) "Checks and reviews"); no classmate or TA reviewed this folder.

## Folder map

| Path | What |
|---|---|
| `agent5/` | the agent: JS4's pipeline plus `gate.py`, `failure.py`, `evalset.py`, `evalset2.py`, `claimcheck.py` |
| `tests/` | 92 offline tests |
| `runs/` | the two live runs, gate proposals, the release |
| `approvals/gate-log.jsonl` | append-only gate events |
| `failure/`, `evidence/` | the SIMULATED trigger and the PLANTED change demo (each in its own copy), my test run |
| `eval/` | labels (mine), inputs, results v1–v3, my findings; `v4/`: candidates, my blind labels, result |
| `claims/` | the claim list, the check and graph |
| `packet/` | the ten documents |
| `review/` | the Claude review, unedited |
| `state/`, `shared/`, `historical/`, `config/`, `FILTER.md` | memory, notes, JS1 ids, configuration, inherited filter |
