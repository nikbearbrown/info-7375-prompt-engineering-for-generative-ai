# Evidence

> Drafted by Claude on 2026-12-20. Checked row by row by Lavanya R on 2026-12-20; residual gaps were added at that check.
> Kinds: **code** = code inspection or a test; **fixture** = output of a real run on a fixture; **model** = a real Claude reply (dated, saved raw); **human** = something a person did or saw; **seeded** = a staged input, labelled as such.

## Claim-to-evidence graph

| Claim | Kind | Evidence | Residual gap |
|---|---|---|---|
| The loop has a budget and code-decided stops | code | `checker/loop.py`; `tests/test_loop.py` (Rule 1–3 tests) | Budgets tested with fakes; no real run came near the limits (most used: 2 of 40 calls). |
| Commands run isolated from the host | code + fixture | `checker/sandbox.py` flags; `tests/test_sandbox.py` (no host files, no env, no network, deleted after crash) on real Docker | Tested against this Docker Desktop only; not a security audit. |
| The gate binds approval to the screen | code + human | `checker/gate.py`, `checker/batch.py`; `tests/test_gate.py`, `tests/test_batch_gate.py`; transcripts in [evidence/gate/](../evidence/gate/) | A typed name is not authentication; anyone at this terminal could approve. The fingerprint covers the README, steps and settings, not the project's other files ([audit finding 4](audit-note.md#3-findings)). |
| An approval is used once | code + fixture | `tests/test_gate.py`; 2026-12-15 second run refused (see [gates](gates.md)) | The used flag is a field in a local JSON file; an edited or copied approval could be reused ([pre-mortem](pre-mortem.md)). |
| A "fail" judged by Claude needs a quote found in the receipt | code + model | `checker/verdicts.py` `decide`; `tests/test_verdicts.py` Case 3, Case 10; every held-out fail that Claude judged (h06, h08, h09, h10) has `citation_verified: true` in its receipt; h07's fail came from preflight (placeholder), with no Claude call | Shows the quote exists, not that Claude read it correctly. |
| Cited files must exist | code + model | `tests/test_file_listing.py`; d04, h06, h08, h09, h10 receipts have `paths_verified: true` | Claude's claims about file **contents** (e.g. "app.py imports greetlib") are not checked. The path check applies only to paths Claude chooses to cite; a reply with no paths skips it ([audit finding 3](audit-note.md#3-findings)). |
| Network outage is not blamed on the README | seeded + model | [controlled failure](../evidence/controlled-failure/README.md): seeded fail → blocked after recovery; 6 real judgments all blocked | Only the phrases on the list are caught. Tested on one outage scenario (local index switched off, pip on Python 3.11). |
| Held-out target met | fixture + model | [results](../eval/RESULTS.md): 5 of 5, 0 of 5 false alarms; run once after the freeze | The baseline also scored 5 of 5: this set does not separate them. One sample of each Claude call. |
| Checker beats the baseline where cause matters | fixture | [results](../eval/RESULTS.md): failure set 4 of 4 vs 1 of 4 (f16, f19, f20) | Four cases, written by the builders. |
| The held-out files remained sealed during tuning. Row 9's problem type was already known, so its result provides weaker independent evidence. | code + human | `eval/SEAL-heldout.txt`, commit `f272798e`; seal check output in the tuning logs | Its descriptions were known while tuning (row 9). |
| Runs from a fresh clone | fixture | [fresh-clone 12-17](../evidence/test-runs/2026-12-17-fresh-clone-same-machine.txt), [fresh-clone 12-20](../evidence/test-runs/2026-12-20-fresh-clone-same-machine.txt) (commit `4d5d6fee`: 126 tests OK, seal unchanged, held-out score reproduced) | Same machine, image already pulled. The fresh-clone checks ran the tests, seal check, replay and scoring, not the full plan → gate → run workflow. See STRANGER-RUN. |

## Commands and observed results

| Date | Command | Observed | Kind |
|---|---|---|---|
| 2026-12-15 | `python3 -m unittest discover -s tests -t .` before any code | every module fails to import ([output](../evidence/test-runs/2026-12-15-all-tests-before-code.txt)) | code |
| 2026-12-19 | same, after recovery and the d04 fix | 126 tests OK ([output](../evidence/test-runs/2026-12-19-tests-after-recovery-and-d04-fix.txt)) | code |
| 2026-12-19 | `python3 -m checker.replay … --quote-contains "ERROR:"` before / after recovery | fail / blocked ([before](../evidence/controlled-failure/2026-12-19-1-seeded-replay-BEFORE-recovery.json), [after](../evidence/controlled-failure/2026-12-19-2-seeded-replay-AFTER-recovery.json)) | seeded |
| 2026-12-20 | `python3 -m checker run-batch out/dev-2026-12-19-c` | dev 3 of 3, failure 4 of 4 ([score](../out/dev-2026-12-19-c/score-checker.md)) | fixture + model |
| 2026-12-20 | `python3 -m checker run-batch out/heldout-2026-12-20` | 5 of 5, 0 false alarms ([score](../out/heldout-2026-12-20/score-checker.md)) | fixture + model |
| 2026-12-20 | `python3 -m checker.baseline eval/batches/heldout.json --out out/baseline-heldout-2026-12-20` | 5 of 5, 0 false alarms ([score](../out/baseline-heldout-2026-12-20/score-baseline.md)) | fixture |
| 2026-12-20 | `python3 -m checker.baseline eval/batches/dev-and-failure.json --out out/baseline-dev-and-failure-2026-12-20` | dev 2 of 3, failure 1 of 4 ([score](../out/baseline-dev-and-failure-2026-12-20/score-baseline.md)) | fixture |
| 2026-12-15 → 12-20 | `python3 -m checker decide …` (4 times, typed by Lavanya R) | 4 approvals ([transcripts](../evidence/gate/)); one more screen refused in writing, not typed through `decide` ([refused](../out/dev-2026-12-19/REFUSED.md)) | human |
| 2026-12-20 | `python3 -m unittest discover -s tests -t .` after the Windows seal fix | 130 tests OK ([output](../evidence/test-runs/2026-12-20-tests-after-seal-windows-fix.txt)) | code |
| 2026-12-20 | stranger's partial run on Windows: tests, `checker.seal check`, replay, score; then `git pull` and `checker.seal check` again | tests OK (16 skipped, no Docker); seal check wrongly reported all 25 files changed, then "unchanged since the seal (25 files)" after the fix ([terminal output](../evidence/stranger-run/2026-12-20-windows-terminal.txt), [STRANGER-RUN.md](../STRANGER-RUN.md)) | human observation |
| 2026-12-20 | `python3 -m checker plan fixtures/failure/f17-greeter-b --out out/demo`, `decide`, `run` (the demo) | line 12 pass, line 13 fail with Claude's quote found in the receipt; a second `run` refused the used approval ([report](../out/demo/report.md), [trace](../out/demo/trace.jsonl)) | fixture + model + human |
