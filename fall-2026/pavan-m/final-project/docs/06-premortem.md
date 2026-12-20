# 06 · Premortem

**Previous:** [05 gates](05-gates.md) · **Next:** [07 evidence](07-evidence.md)

## The prediction, written before anything was built
> It will name the symptom as the cause — for example, blaming the API when the database was slow — because the
> loudest error dominates the log.

DECISIONS 9 in [DECISIONS.md](../DECISIONS.md), commit `0e089c44`, before any code existed. Kept unchanged.

## What happened
| Where | Predicted | Observed |
|---|---|---|
| Claude v1, first live call (dev-02) | blames the gateway | `db_slow`, decisive line cited. Not borne out |
| Keyword baseline, dev | — | answered `dependency_failure` on 7/7: the loudest lines, every time |
| Keyword baseline, held-out sets 1 and 2 | — | `dependency_failure` on 10/10 and 10/10 |
| Claude v1, dev-07 | — | wrong 3/3 (`db_slow`), misled by "slow query" lines my service's timer produced: a different failure from the one I predicted |
| Claude, both held-out sets, all versions | — | 15/15 causes each time; the premortem's failure never appeared in a real Claude run |

So the failure I predicted happened to the **baseline**, not to Claude. Claude's real failures were different:
trusting misleading evidence (dev-07, abl-04) and inferring a cause from circumstantial lines (abl-02, abl-07).

## Triggered on purpose
Because real runs never produced it, I triggered it: controlled failure D, with my prediction committed first
(`30f6c5ab`). The independent citation-support check caught it while the seen check passed, I refused it at the
gate, and the real v2 re-run recovered `db_slow` 3/3, which I approved. Details: [07 evidence](07-evidence.md#controlled-failures)
and [09 audit-note](09-audit-note.md).
