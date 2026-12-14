# 07 — Evidence

Each item links to the record and quotes it; `check_links.py` fails if a quote is not in its file.

Skip rate on the seeded set: [EVAL_REPORT.md](../EVAL_REPORT.md)

> Skip rate: 0.75 (6 of 8 postings skipped; threshold 0.50)

Supervised run on the approved real shortlist, gate result: [gate-decision.txt](../runs/supervised-2026-12-14T012150Z/gate-decision.txt)

> decision: approve

Supervised run log (LIVE; GET only to allow-list hosts; of 67 postings 2 open, 1 closed, 50 cut short by the network proxy and logged as errors): [run.log](../runs/supervised-2026-12-14T012150Z/run.log)

> gate: approve - every predicate line holds

Approval expiry: [APPROVAL.md](../APPROVAL.md)

> An approval expires 72 hours after the time written next to the approved fingerprint.

Fix confirmed after the controlled failure: [failure/PREDICTION.md](../failure/PREDICTION.md)

> After the fix, the same `verify.py` run must print `skip-rate: PASS` again.

Old suite before JS5: [FRICTIONAL.md](../FRICTIONAL.md)

> the old suite was green: 351 passed, 0 failed.
