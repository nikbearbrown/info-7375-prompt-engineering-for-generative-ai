# JS4: The Plan, the Evidence, and the Memory

**Author:** Prasad Shinde · INFO 7375, Northeastern University · Job-Search Agent 4
**Folder:** fall-2026/prasad-s/js4-plan-evidence-memory/
**Started from:** my JS3 folder (js3-filter-tool-score/) at fbfebef8, copied in unchanged at JS4-CP4 (96ee54d8). The JS3 folder itself was not changed.

## Language and toolchain
- Python 3.11 or newer, standard library only; tests with unittest. On my machine: Python 3.13.17, run as python3.13 (the Mac's python3 is 3.9.6, too old). No pip install.
- macOS shell tools for the records: git, shasum, rsync, and curl for the one probe.
- Claude Code (the desktop app) built the code from my prompts. Claude (Claude.ai) reviewed my documents and drafted text, scripts and commands at my request. Every commit message and changelog says which; the decisions are mine (SIGNOFF.md, the driver's seat).

## Where things are
| What the brief asks for | Where it is |
|---|---|
| The plan, with its review | PLAN.md v2.2: steps, graph, evidence on the edges, stops, budgets (§0–§5); the review, R1–R11, and the counterexample (§6); amendment A1 (§8). Verification: review/verify_2026-11-26.txt. |
| Code and tests | agent/, tools/, tests/ (597 tests) |
| The tool evidence matrix and the check outputs | EVIDENCE_MATRIX.md v1.4, results in §5; output/checks_*.json and evidence/seeded/*/output/checks_*.json |
| State file versions | state/state_v1.json (Run 0), state_v2.json (Run 1), state_v3.json (Run 2); format in CONTRACT.md v0.13 item 4 |
| The stale-write rejection | Seeded run (b): evidence/seeded/run_b/ and review/run_b_result.txt; also the premortem trigger and run (c1) |
| The two-day diff | output/two_day_diff_v2_v3.txt (2026-11-28 to 2026-11-29: no changes) and output/diff_v1_v2.txt (2026-11-17 to 2026-11-28); review/run_2_result.txt |
| Fresh is not true, confirmed by a lookup | Run 1's ten lookups: review/run_1_result.txt |
| The premortem and the triggered failure | PREMORTEM.md v1.2, result in §6; review/trigger_*.txt; evidence/seeded/premortem/. The fix: PLAN.md §8 (A1), review/a1_runs_*.txt, evidence/seeded/a1_c1/ and evidence/seeded/a1_c2/ |
| Two watchers, one notes file | CONTRACT.md v0.17 item 15 (not independent, and why); evidence/seeded/premortem/notes.md and evidence/seeded/a1_c2/notes.md |
| Sign-off and driver's seat | SIGNOFF.md |
| Sources | SOURCES.md |
| Friction | FRICTIONAL.md |
| The rules the code follows | CONTRACT.md v0.18 and GATE.md v0.6; FILTER.md v2.1 and SEAL.md, unchanged from JS3 |

## Exact commands (from this folder)
- Tests: `python3.13 -B -m unittest discover -s tests` (597 tests, OK at JS4-CP19b).
- Run 0, the seeded baseline: `python3.13 -B -m agent.run0`. It needs the checked 2026-11-17 bodies in evidence/seed_2026-11-17/. They are kept out of git; SHA256SUMS_2026-11-17T195339Z.txt in that folder lists their hashes.
- A live run (Run 1, Run 2): `python3.13 -B -m agent`
- Seeded runs, each in a throwaway copy of this folder, never in this folder:
  - (a), the planted error: `python3.13 -B -m tools.build_run_a_prior <copy>`, then, in the copy, the five `--seed` options in review/run_a_prediction.txt with `--plant-new-count greenhouse:duolingo=99`.
  - (b), the stale write: the same seeds with `--test-hook second-write-before-s7`.
  - (c), the premortem trigger, and (c1) and (c2): `python3.13 -B -m tools.build_trigger_seed <copy>`, then the command in review/trigger_prediction.txt, with the hook for (c) and (c1) and without it for (c2).
- The two-day diff: `python3.13 -B -m tools.state_diff state/state_v2.json state/state_v3.json`
- The notes check: `python3.13 -B -m tools.check_notes <folder>`
- The probe: `bash probes/probe_2026-11-27.sh`. It ran once, on 2026-11-27; its mkdir refuses to run it twice into the same folder.

## What ran
| Run | When (UTC) | Where | What it showed | Record |
|---|---|---|---|---|
| Probe | 2026-11-27 | curl, outside the agent | Greenhouse's single-posting form passed both controls; Ashby has no public form, so Notion is list-only | probes/, JS4-CP6b |
| Run 0 | 2026-11-27 23:39:58 | this folder, seeded | state version 1 from the checked 2026-11-17 bodies: 1,165 ids, no sealed id | JS4-CP10 |
| (a) | 2026-11-28 00:22:02 | throwaway copy | the planted 99 caught against 42, and withdrawn | review/run_a_*.txt |
| (b) | 2026-11-28 01:18:38 | throwaway copy | the stale write rejected; exit incomplete | review/run_b_*.txt |
| Run 1 | 2026-11-28 19:21:41 | this folder, live | 127 new and 147 gone; the controls passed; ten lookups confirmed "fresh is not true" | review/run_1_*.txt |
| Run 2 | 2026-11-29 17:22:12 | this folder, live | no change, with bodies byte-identical to Run 1's; no notes.md created | review/run_2_*.txt |
| (c), the trigger | 2026-11-29 18:01:57 | throwaway copy | the notes got ahead of memory, as PREMORTEM.md §2 predicted | review/trigger_*.txt |
| (c1) and (c2) | 2026-11-29 19:06:56 | throwaway copies | after A1: no notes on a rejected write, and all 22 notes backed on an accepted one | review/a1_runs_*.txt |

Every run's prediction was committed before it ran, and each result file goes through the prediction point by point.

## Things a reader should know
- Board response bodies stay out of git (.gitignore, JS4-CP10): they hold every posting's text, the final project's sealed postings included. Their sidecars, which carry SHA-256s, are committed.
- This folder has no notes.md. Run 2, the only live run after S6 existed, had nothing to note. The notes the watchers wrote are in evidence/seeded/premortem/ and evidence/seeded/a1_c2/.
- The code names EVIDENCE_MATRIX.md v1.3. v1.4 added only §5's results, so every run ran under v1.3's rules.
- No JS4 run opened, labeled or counted the final project's sealed set (vault/final_heldout_ids.tsv, SHA-256 62174255…e98, unchanged). Every committed run's files were checked for its 20 ids, and none occurs.