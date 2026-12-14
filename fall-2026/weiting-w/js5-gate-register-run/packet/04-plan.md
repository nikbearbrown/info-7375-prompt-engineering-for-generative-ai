# 04 — Plan

The plan for JS5, and the order it had to run in.

JS4 made the plan a data file — [`../../js4-plan-evidence-memory/plan/plan.json`](../../js4-plan-evidence-memory/plan/plan.json) — with 22 steps, 40 edges and a runner
that executes the data rather than a hard-coded order. JS5's plan is smaller and its
ordering constraint is stricter, because the ordering is itself the evidence.

## The order, and why each step had to come where it did

| # | step | had to come before | why |
|---|---|---|---|
| 1 | `APPROVAL.md` v1.0 | any gate code | an approval rule written after the gate is a description of the gate, not a rule for it. Committed alone so `git log --name-status` shows it |
| 2 | the failure prediction and the evaluation set | any gate code | a premortem written after the failure is not a premortem, and a prediction edited to match is not a prediction |
| 3 | the gate, the fingerprint, the tests | the run | so the run is executing a committed rule |
| 4 | `REGISTER.md` | the run | so the data rules are not written with the run's results in hand |
| 5 | the review sheet | the decision | a decision made without reading is not a decision |
| 6 | **the human decision** | anything downstream | the whole point |
| 7 | the controlled failure | the claim that it was caught | it had to actually run |
| 8 | the claim graph and this packet | the audit | so a reviewer has something to audit |
| 9 | the reviewer's look, and my prediction of what they would find | each other, in that order — **prediction first** | a prediction written after the findings is a summary |
| 10 | the decision and the sign-off | last | the signature is the last thing, and it may be withheld |

## What is pinned, and by what

- Step 1 and 2's ordering: `git log --name-status --reverse` for this folder. The first
  commit contains `APPROVAL.md` and nothing else.
- Step 3's two-column discipline: every check in `tests/` is exercised against something
  it should pass and something it should fail.
- Step 7's prediction: [`../failure/PREDICTION.md`](../failure/PREDICTION.md), committed
  before `approval/` existed, and reproduced as a test
  (`test_the_controlled_failure_a_location_change_passes_p4_and_fails_p5`).
- Step 9's ordering: the prediction is in its own commit, before the commit that records
  the findings.

## What the plan did not anticipate

The plan assumed the interesting failure would be the one I designed. The interesting
failure was the one I found while building the evaluation set — that the location gate
never runs — and it is not in the list above at all, because I did not know about it
when the list was written. The plan survived because step 2 put the evaluation set
before the gate; had it come after, I would have built the gate around a proposal I
thought was sound.

## Links out of this document

- `../../js4-plan-evidence-memory/PLAN.md` — the plan-as-data this one inherits from
- `../failure/PREDICTION.md` — contains `A premortem written after the failure is not a
  premortem, and the same is true of a prediction.`
- `../APPROVAL.md` — contains `The ordering is the point`
