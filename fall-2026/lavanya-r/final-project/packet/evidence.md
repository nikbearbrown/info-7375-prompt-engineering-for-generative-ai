# Evidence

> **DRAFT by Claude, 2026-12-20.** Lavanya R checks every row by opening its target.
> Kinds: **code** = code inspection or a test; **fixture** = output of a real run on a fixture; **model** = a real Claude reply (dated, saved raw); **human** = something a person did or saw; **seeded** = a staged input, labelled as such.

## Claim-to-evidence graph

| Claim | Kind | Evidence | Residual gap |
|---|---|---|---|
| The loop has a budget and code-decided stops | code | `checker/loop.py`; `tests/test_loop.py` (Rule 1–3 tests) | Budgets tested with fakes; no real run came near the limits (most used: 2 of 40 calls). |
| Commands run isolated from the host | code + fixture | `checker/sandbox.py` flags; `tests/test_sandbox.py` (no host files, no env, no network, deleted after crash) on real Docker | Tested against this Docker Desktop only; not a security audit. |
| The gate binds approval to the screen | code + human | `checker/gate.py`, `checker/batch.py`; `tests/test_gate.py`, `tests/test_batch_gate.py`; transcripts in [evidence/gate/](../evidence/gate/) | A typed name is not authentication; anyone at this terminal could approve. |
| An approval is used once | code + fixture | `tests/test_gate.py`; 2026-12-15 second run refused (see [gates](gates.md)) | — |
| A "fail" needs a quote found in the receipt | code + model | `checker/verdicts.py` `decide`; `tests/test_verdicts.py` Case 3, Case 10; every held-out fail has `citation_verified: true` in its receipt | Shows the quote exists, not that Claude read it correctly. |
| Cited files must exist | code + model | `tests/test_file_listing.py`; d04, h06, h08, h09, h10 receipts have `paths_verified: true` | Claude's claims about file **contents** (e.g. "app.py imports greetlib") are not checked. |
| Network outage is not blamed on the README | seeded + model | [controlled failure](../evidence/controlled-failure/README.md): seeded fail → blocked after recovery; 6 real judgments all blocked | Only the phrases on the list are caught. |
| Held-out target met | fixture + model | [results](../eval/RESULTS.md): 5 of 5, 0 of 5 false alarms; run once after the freeze | The baseline also scored 5 of 5: this set does not separate them. One sample of each Claude call. |
| Checker beats the baseline where cause matters | fixture | [results](../eval/RESULTS.md): failure set 4 of 4 vs 1 of 4 (f16, f19, f20) | Four cases, written by the builders. |
| Held-out set was not tuned on | code + human | `eval/SEAL-heldout.txt`, commit `f272798e`; seal check output in the tuning logs | Its descriptions were known while tuning (row 9). |
| Runs from a fresh clone | fixture | [fresh-clone 12-17](../evidence/test-runs/2026-12-17-fresh-clone-same-machine.txt) | Same machine, image already pulled. See STRANGER-RUN. |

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
