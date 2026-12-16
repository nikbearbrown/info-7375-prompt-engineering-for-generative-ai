# Controlled failure: fan-out double counting (SEEDED)

**Prediction** (CONTRACT.md §7, committed `59d2b67` on 2026-12-16 before any agent code, not edited):
the agent's own check passes; the independent plain-Python recompute disagrees; the report card marks it FAIL, cause
fan-out; the review page shows the disagreement before anything is published.

**Trigger** (SEEDED, not Claude: a scripted model returns the gold SQL for every dev question except D10, where it
returns the fan-out query that sums `Invoice.Total` once per Rock invoice line):

```bash
python3 tools/stage_failure.py 20261216-dev-SEEDED-fanout
python3 tools/independent_check.py 20261216-dev-SEEDED-fanout
```

**Observed** (files in this folder, run folder `runs/20261216-dev-SEEDED-fanout/`):

| Predicted | Observed | Record |
|---|---|---|
| own check passes | **passed**: stop `answered`, attempts 1, no failed own-check history | 1-trigger-D10.json |
| report card FAIL, cause fan-out | **FAIL**, cause `fan-out` | 1-trigger-summary.txt |
| independent recompute disagrees | **DISAGREES**: agent revenue is **4.62×** the recompute; Germany and France also swap places | 2-independent-check.txt |
| review page shows it | D10 shows FAIL with the agent result, gold result and recompute side by side | runs/20261216-dev-SEEDED-fanout/review.html |

Live Claude did **not** make this mistake on D10 in 3 live dev runs (FINDINGS F2), which is why it was seeded.

**Recovery:** to be reviewed and chosen by Riya (her words below), then re-run and checked independently again.
