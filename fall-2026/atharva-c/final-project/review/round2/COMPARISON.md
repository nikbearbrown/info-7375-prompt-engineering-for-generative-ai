# Audit round 2: predictions against findings

Atharva's predictions: [PREDICTIONS.md](PREDICTIONS.md), committed in `865d432` before the review. Findings: [findings.md](findings.md). This table only maps the predictions to the findings. Rulings (genuine or false positive) are Atharva's, in [AUDIT_NOTE.md](../../AUDIT_NOTE.md).

| Prediction | What the reviewer reported | Match |
| :--- | :--- | :--- |
| **P1:** oracle isolation leak, or an oracle passing vacuously | Checked and sound: role `loop` cannot read `faults/oracles.json`, and every oracle fails on its faulted copy on all 10 seeds, on dev and on held-out. | **not found** |
| **P2:** unescaped row values break `explain.md` | Not reported. The related finding 9 is that the example row may not be one the check flags, which is a different problem. | **not found** |
| **P3:** state carrying over between seeds | Checked and sound: the table prefixes per seed cannot collide, and `detectable()` re-applies the fault deterministically. Finding 8 (detectability for later seeds is computed and then discarded) is related but is not carry-over. | **not found** |
| **P4:** `--baseline` input not validated (missing keys, duplicate ids, crash, misleading comparison) | Finding 1 (an invalid baseline crashes after the reserve ledger is written, HIGH), finding 2 (duplicate ids, wrong verdict), finding 3 (empty baseline reported as met; no hash, not checked as person-written). | **hit** |
| *not predicted* | Finding 4 (the false-alarm target can be met by padding the suite), 5 (rounding), 6 ("15/18" label on 8 faults), 7 (dev and held-out mixed in the seed line), 9 (`explain` row), 10 (crash on an empty suite), 11 (tests weaker than their names) | **missed** |

Score: 1 of 4 predictions hit, and it covers 3 of the 11 findings, including the only HIGH one.
