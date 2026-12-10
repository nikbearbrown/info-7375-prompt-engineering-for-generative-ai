# evidence

Packet document 7 of 10 (Ch15 L108, L124). Reproducible commands and what they showed. Each row is labelled with its **kind** of evidence:
- **code** inspection;
- deterministic **fixture**;
- **model** output;
- **human** observation;
- **external** product behaviour, a live board.

The brief's success condition maps to E1–E3.

## Environment
- macOS (Darwin 25.2), Python 3.9.6 (`/usr/bin/python3`), standard library only.
- All commands run from `js5-gate-register-run/`.

## The evidence table

| # | Kind | Command | Observed (2026-12-10) | Record |
|---|---|---|---|---|
| E1 | external + code | `python3 -I js5.py execute --decision D-20261210T093938Z-8216816a --label f1-execute-stale` | **REFUSED**, fingerprint mismatch. 63/63 listed postings changed: 9 dead, 50 `updated`-only | [execute.json](../runs/2026-12-10T09-41-32Z-f1-execute-stale/execute.json) |
| E2 | external + code | `python3 -I js5.py execute --decision D-20261210T100333Z-cfcc24f7 --label recovery-execute` | **WRITTEN**. 62 requests, all 200, 0 changes | [execute.json](../runs/2026-12-10T10-03-49Z-recovery-execute/execute.json), [shortlist](../shortlist/approved-2026-12-10.json) |
| E3 | external + code | the same decision again, `--label replay-attempt` | **REFUSED**: already used | [execute.json](../runs/2026-12-10T10-04-07Z-replay-attempt/execute.json) |
| E4 | external | `python3 -I js5.py propose --mode live --label recovery-live-2` | 909 evaluated: 837 skip, 1 escalate, 71 keep | [evaluated.jsonl](../runs/2026-12-10T09-48-26Z-recovery-live-2/evaluated.jsonl), [review sheet](../proposals/P-20261210T094826Z-2.review.md) |
| E5 | external + fixture | `python3 -I js5.py eval --label eval-locked`, and again as `eval-post-fix` after the fixes | 9/10 as locked (K2 ✗ as predicted). Gate 11/11. E8 planted lie held | [eval-report.md](../runs/2026-12-10T09-20-40Z-eval-locked/eval-report.md) |
| E6 | fixture | `python3 -I -m unittest discover -s tests -t .` | 40 tests OK | [notes/fixes-tests-after-2026-12-10.txt](../notes/fixes-tests-after-2026-12-10.txt) |
| E7 | fixture | `python3 -I scripts/wrong_versions.py` | WV1, WV2 and WV3 each caught | [claims/wrong-versions.txt](../claims/wrong-versions.txt) |
| E8 | fixture | tests for the fixes, run **before** the fixes | 4 failed, then 2 failed (overlap bug found), then 1 failed (timestamp); all pass after | [before](../notes/fixes-tests-before-2026-12-10.txt) / [after](../notes/fixes-tests-after-2026-12-10.txt) |
| E9 | code | `python3 -I scripts/recompute_claims.py` (reads JSON, imports no agent code) | every report number reproduced | [claims/recompute.txt](../claims/recompute.txt) |
| E10 | human | Mayank ran `js5.py decide` twice in his own terminal | decisions at 09:39:38Z and 10:03:33Z, `recorded_by` "Mayank Bhadrasen (terminal)" | [decisions/](../decisions/), [notes/f1-chat-2026-12-10.txt](../notes/f1-chat-2026-12-10.txt) |
| E11 | human | Mayank opens https://job-boards.greenhouse.io/anthropic/jobs/5161402008 | _pending_ | — |
| E12 | model | Claude Opus 5.5 critique of the frozen packet (A1) | _pending_ | `review/` |

## Checks that can disagree, and what they share

| Claim | Producer | Independent check | Fails differently because | Still shared |
|---|---|---|---|---|
| A listed posting is live and unchanged | the builder: board **list**, `boards.parse` | `fresh.py`: **per-posting** endpoint, its own field mapping | different resource, different parser, different time | `html_to_text` + `norm` before hashing; Greenhouse's back end |
| Numbers in the report | `js5.py` | `recompute_claims.py` | counts the JSON records directly, imports no agent code | the records themselves |
| The gate rejects the wrong versions | `gate.py` / `canon.py` | `wrong_versions.py` mutants run against the tests | it changes the code under test and keeps the tests | the tests were written by the same author (Claude Code) as the gate |

The shared column is what JS4's evidence matrix called "what both still share" ([EVIDENCE-MATRIX.md](../../js4-plan-evidence-memory/EVIDENCE-MATRIX.md)). The Greenhouse per-posting check is the same one JS4 used for liveness, at S5.
