# 06 · Premortem

**Predicted before the build** (CONTRACT.md §7, committed `239ffee` on 2026-12-16 before any agent code; not edited):
fan-out double counting on a revenue question that needs `InvoiceLine`. The agent's own check passes; the independent
plain-Python recompute disagrees; the report card marks FAIL, cause fan-out; the review page shows it.

| Prediction | Happened? | Record |
|---|---|---|
| own check passes | **yes** (answered, attempt 1) | [controlled-failure/1-trigger-D10.json](../controlled-failure/1-trigger-D10.json) |
| card: FAIL, cause fan-out | **yes** | [controlled-failure/1-trigger-summary.txt](../controlled-failure/1-trigger-summary.txt) |
| independent check disagrees | **yes**, 4.62× too high; Germany and France swap places | [controlled-failure/2-independent-check.txt](../controlled-failure/2-independent-check.txt) |
| triggered on purpose (SEEDED), live Claude recorded separately | **yes**; live Claude never made this mistake (FINDINGS F2, F9) | runs/20261216-dev-SEEDED-fanout/ |

**Failures I did not predict** (found by running, logged in [FINDINGS.md](../FINDINGS.md)): Claude refuses writes
before the policy is reached (F3); a hidden `DROP` was retried instead of refused (F5); my own pre-code test encoded
that wrong behavior (F7); my first independent check cried wolf on an extra column (F6); "every invoice line" was
silently cut to 200 rows (F4); the questions were too easy for Claude (F2, F9).

Full record and Riya's recovery review: [controlled-failure/README.md](../controlled-failure/README.md)

Back: [05-gates.md](05-gates.md) · Next: [07-evidence.md](07-evidence.md)
