# plan — Job-Search Agent 5 (nishant-u)

Part of the ten-document packet. Drafted by Claude on 2026-12-12 for Nishant U to review. The run itself
follows JS4's plan unchanged ([PLAN.md v2](../PLAN.md#goal)). JS5 adds the steps after the run, and those
steps invoke the gates.

## Steps of one run (JS4, unchanged)
P1 snapshot → P2 fetch boards → P3 diff → P4 per-job checks → P5/P6 claims and checks → P7 proposal →
P8 commit memory → P9 report → P10 recount ([PLAN: Steps](../PLAN.md#steps-inputs--outputs-permissions)).
Each edge carries evidence a stranger can test ([PLAN: Evidence on the edges](../PLAN.md#evidence-on-the-edges-a-stranger-can-test-each)),
and each claim type has a check that fails differently
([EVIDENCE-MATRIX](../EVIDENCE-MATRIX.md#evidence-matrix--job-search-agent-4-chapter-11)).

## Steps after the run (JS5)
| Step | Command | Produces | Depends on | Gate? |
|---|---|---|---|---|
| A1 propose | `python -m agent5 propose --run-id <run>` | `approved/proposals/<run>-<fp12>.json`, excluding refused keys | memory, the run's raw meta, outcomes.jsonl | no |
| A2 review | `python -m agent5 review --proposal …` | prints 8 entries (round-robin) and the 12-character prefix | A1 | no |
| A3 decide | `approve` / `refuse` / `defer` / `escalate` | `approved/decisions/<id>.json` or an outcomes line | A2, by Nishant U | records only |
| A4 apply | `python -m agent5 apply --decision <id>` | `approved/<id>.md`, or a logged refusal | A3 approve, plus **current** memory and refusals | **yes** ([gates.md](gates.md)) |

## Stop conditions
- **PAUSE** in the folder: run and apply refuse ([REGISTER](../REGISTER.md#owner-and-purpose)).
- **Halt, defer, refuse** inside a run, as in JS4 ([PLAN: Stop conditions](../PLAN.md#stop-conditions-and-refusal-paths)).
  "Incomplete" is now the normal exit, because the per-job backlog is larger than the budget
  ([FRICTIONAL: "R6: the backlog is real"](../FRICTIONAL.md#2026-11-29--r6-the-backlog-is-real-and-incomplete-is-now-the-normal-exit)).
- **Expiry:** a proposal expires 48 hours after creation. An approval after that point counts for nothing.

## Budgets
- Per run: 10 requests, 60 seconds, 6 per-job checks, 1 retry ([PLAN: Budgets](../PLAN.md#budgets-per-run-5-8-22)).
- Per review: an attention budget of 8 entries ([APPROVAL: Attention budget](../APPROVAL.md#attention-budget)).

## Replanning triggers
- **The gate refuses at apply:** never retry the same decision. Build a new proposal from the new memory,
  review it, then approve or refuse. This was done once
  ([CONTROLLED-FAILURE: Results](../CONTROLLED-FAILURE.md#results-written-after-the-trigger)).
- **An evaluation disagreement:** recorded, not patched with a rule
  ([EVALUATION: Disagreements](../EVALUATION.md#disagreements-stated-plainly)).
- **A new claim producer bug** (the one-"$" pay range): documented. A fix would be a new FILTER/claims
  version, decided by Nishant U ([CLAIMS](../CLAIMS.md#the-graph), row C7).
