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
- **PAUSE** in the folder: `run`, `propose`, `evaluate` and `apply` refuse. `approve` can still record a
  decision, which `apply` then refuses ([REGISTER: Amendments](../REGISTER.md#amendments)).
- **Halt, defer, refuse** inside a run, as in JS4 ([PLAN: Stop conditions](../PLAN.md#stop-conditions-and-refusal-paths)).
  "Incomplete" is now the normal exit, because the per-job backlog is larger than the budget
  (JS4's FRICTIONAL.md, entry "2026-11-29 — R6: the backlog is real, and 'incomplete' is now the normal exit", at commit `fb983140`).
- **Expiry:** [APPROVAL: "48 hours after the proposal is created, or earlier if a later run changes the memory record of any posting on it"](../APPROVAL.md#the-proposal).
  The code enforces the 48 hours directly. It enforces "or earlier" only at `apply`, through the fingerprint,
  because every live run changes `last_seen`.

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

## Revisions after the audit (2026-12-12)
Made on Nishant U's verdicts in [audit-note.md](audit-note.md#findings-and-my-judgments). Text as first committed is in commit 91368ec9.
- **B1.** Before: "a proposal expires 48 hours after creation". APPROVAL's "or earlier" clause was missing.
- **B7.** Before: "PAUSE in the folder: run and apply refuse". It now matches the code and the REGISTER amendment.
- **Link fix, 2026-12-12 (after the audit):** FRICTIONAL.md in this folder is now JS5's log, so the R6-backlog link points to JS4's FRICTIONAL.md at commit `fb983140` instead.
