# Evidence

*Packet document 7 of 10 (Chapter 15). Exact commands and observed results, separated by kind: code inspection, fixture output, model output and human observation. Drafted by Claude Code on 2026-12-18 from runs made that day; it is updated as later steps run. Commands are run from the `final-project` folder. "Printed" means the result was printed and not saved to a file.*

## 1. Code inspection

| Check | Command | Observed on 2026-12-18 | Saved? |
|---|---|---|---|
| Reuse: every copy equals its source, every adaptation equals its source plus its recorded diff, every source hash matches git history | `python3 -B check_reuse.py --strict` | 44 passed, 0 failed, 0 skipped | Printed |
| Static checks inside the suite: no sending, login or model API; network calls only in `liveness.py`; only the review page decides or revokes; record files opened create-only | Part of the test suite below ([tests/test_gate_regressions.py](../tests/test_gate_regressions.py)) | Pass | Printed |
| Privacy: no real personal data in the folder | A grep of the folder for my e-mail address, my home-directory path and my machine's user name | 0 matches | Printed |

## 2. Fixture output (SYNTHETIC, HISTORICAL or SIMULATED data; no network)

| Check | Command | Observed on 2026-12-18 | Saved? |
|---|---|---|---|
| The test suite, network blocked | `python3 -B -m unittest discover -s tests` | 212 tests, OK, on Python 3.9.6 and 3.13.5. In a sparse clone without the JS folders: 204 run, 8 skipped | Printed |
| Planted wrong versions | `python3 -B wrong_versions.py` | 107 of 107 caught, each by at least one failed assertion; 1 of 1 known gap still open (GAP15); 0 blocked network attempts; exit 0 | Printed |
| Deliberate failure cases D1–D5 ([EVALUATION-DESIGN.md §4](../evaluation/EVALUATION-DESIGN.md)) | `python3 -B evaluation/failure_cases.py` | D1–D4 met; D5 waits for my judgment. None of the 26 postings used is in the evaluation pool. Three runs (Python 3.9.6 and 3.13.5) gave identical results | [failure-cases-20261218T070659Z.json](../evaluation/results/failure-cases-20261218T070659Z.json) |
| JS5's 53 development cases (a regression check, not new evidence) | `python3 -B evaluation/evaluate.py --set js5 --print-only` | 53 of 53 agree; misses 0 of 17 labeled keep; wrong keeps 0 of 17 proposed; reasons with evidence 53 of 53 | Printed |
| The evaluation pool | `python3 -B evaluation/build_pool.py` | 1,622 postings, 1,090 removed, 532 left: S1 8, S2 187, S3 337 | Printed |
| One offline run of the agent (SIMULATED), in a scratch copy of the folder | `python3 -B agent.py --offline --run-id cf-1` | 76 evaluated: 36 proposed (10 in batch 1, 26 deferred by the attention budget), 39 skipped, 1 escalated; nothing approved | Printed |
| The review page's forms in a real browser: headless Chrome 159, scratch script, SYNTHETIC project | Not part of the repository ([README, Known limitations](../README.md#known-limitations-on-2026-12-18)) | Before the Referrer-Policy fix: approve, refuse, revoke and pause from the page refused (`Origin: null`). After: all four recorded; the same form posted from another local port or a `data:` page refused (`bad_origin`) | Printed |

## 3. Model output

**None.** The system calls no model at runtime ([N3](../CONTRACT.md)). Claude Code's part in building it is described in the README and in [FRICTIONAL.md](../FRICTIONAL.md).

## 4. Human observation

| What | Recorded where |
|---|---|
| My judgment of D5: whether each recorded reason explains why keyword overlap is insufficient (H16–H18) | Not recorded yet |
| A real decision at the gate | None made yet |

## 5. Not run yet

The development evaluation and tuning, the rewording tests, the held-out evaluation, the controlled failure ([pre-mortem.md](pre-mortem.md)), the supervised live run, the independent review, and the stranger run.
