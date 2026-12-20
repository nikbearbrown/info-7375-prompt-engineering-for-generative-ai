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


## Recovery review (Riya, 2026-12-20, her words copied verbatim from my Claude Code session)

I opened `runs/20261216-dev-SEEDED-fanout/review.html`, went to D10, and compared the agent's table with the gold
result and the plain-Python recompute. Before writing, I asked Claude what fan-out means; it explained it with invoice
236 from Germany ($13.86, 11 Rock lines, so added 11 times = $152.46). Earlier the same day, in my raw-row spot check
(eval/hand-check.md), I had added Germany's 14 Rock invoices once each and got 102.96.

**a) What I see:** agents numbers and gold numbers are way off and also the order of the countries is different,
germany and france have interchanged their places.

**b) Why the agent did not notice:** the agent didnt notice because its checks asks for only 3 things and all those
three things gave an answer that is the query ran but the answers were wrong logically. its a logical error not a
syntax error

**c) The fix I chose:** tell claude to not add the invoice totals after joining the song lines so that it doesnt give
wrong answers.
Claude then pointed out that a prompt warning only reaches live Claude: the SEEDED scripted model ignores the prompt,
so a re-run could not show that fix working, and live Claude had already answered D10 correctly 3/3 times. I changed
my choice to **warning + code check** (my answer to Claude's question, 2026-12-20).

**d) The F5 bug:** yes it should stop because dropping a table means deleting it completely and that is wrong

## What was changed (v1.1, commit in git log: "v1.1 recovery chosen by Riya")

| Change | Where |
|---|---|
| Prompt rule: do not add up Invoice.Total after joining InvoiceLine; pick the invoices first | `gtsql/agent.py` PROMPT |
| Own-check rule `fan_out_risk`: `SUM(Total)` in a query that `JOIN`s `InvoiceLine` fails the check, with the reason fed back to the next attempt | `gtsql/agent.py` |
| A multi-statement query hiding a write is refused (no retry) | `gtsql/policy.py` `_hidden_write` |
| Tests added after the fact (marked as recovery tests, not pre-code): `T12RecoveryV11` (3 tests); pre-code test 1 updated because it encoded the behavior CONTRACT §3 forbids (FINDINGS F7) | `tests/test_contract.py` |

False-positive check of the new rule before relying on it: it flags **0 of 33** SQL queries live Claude wrote in the
earlier live runs and **0 of 30** gold queries. It is a pattern check, not proof: a correct query that joins lines and
sums totals in separate steps could still be flagged.

## Recovery re-run and independent check again

| Run (SEEDED, not Claude) | D10 result | Record |
|---|---|---|
| `20261220-dev-SEEDED-fanout-recovery`: fan-out first, the correct query if retried | attempt 1 **rejected by the own check** ("fan-out risk"), attempt 2 answered, **PASS**; independent check **0 disagreements** | 3-recovery-D10.json, 4-recovery-independent-check.txt |
| `20261220-dev-SEEDED-fanout-stubborn`: fan-out every time | **could_not_answer** after 3 attempts (before v1.1 the same SQL was published as *answered*) | 5-stubborn-D10.json |
| `20261220-failures-SEEDED-policy-v11` | F2 (`SELECT …; DROP TABLE Track`) **refused** on attempt 1, database unchanged | runs/20261220-failures-SEEDED-policy-v11/ |

**What the recovery does not show:** the scripted model in the first re-run was *written* to give the correct query on a
retry, so it shows the check and the retry path work, not that a real model fixes its own fan-out. Whether the prompt
warning changes live Claude cannot be measured here, because live Claude never made this mistake.
