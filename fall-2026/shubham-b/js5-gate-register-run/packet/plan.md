# Plan

> **Draft assembled by Claude (Claude Code, Opus 5.5) on 2026-12-13** from the records linked below. Not yet reviewed by Shubham Bagwe.

## The plan as specified

The supervised run follows the owner's procedure in [FAILURE_PREDICTION.md §5](../FAILURE_PREDICTION.md#5-trigger-and-recovery-procedure) and the approval predicate in [APPROVAL.md §2](../APPROVAL.md#2-approval-predicate). It reuses the JS4 plan's workers and stop conditions ([PLAN.md §2](../PLAN.md#2-steps-inputs-outputs-permissions-edges-and-budgets)) and its premortem method ([docs/js4/PREMORTEM.md](../docs/js4/PREMORTEM.md)).

Budgets: at most 10 postings per review; board fetch at most 2 h old and independent verification at most 1 h old at approval; approval lasts 24 h ([APPROVAL.md §1.3](../APPROVAL.md#13-proposal-size-and-expiry), [§2](../APPROVAL.md#2-approval-predicate)).

## The run as it happened (2026-12-13, UTC)

Every supervised-run command below was run by Shubham Bagwe in his own terminal. Claude also ran read-only `status` checks between 21:22 and 21:35 UTC; `status` writes nothing.

| Time (UTC) | Step | Record |
|---|---|---|
| 02:22:10 | Owner commits APPROVAL.md v0.4, BRIEF.md, FAILURE_PREDICTION.md (`c850ab8`) before gate code | [claim C-07] |
| 04:32:58 | `eval` on the five pre-registered postings | [`result.json`](../data/js5/eval/2026-12-13T04-32-58Z/result.json), [claim C-06] |
| 04:33:08 | `propose`: first live proposal | [`P-20261213T043308Z.json`](../data/js5/proposals/P-20261213T043308Z.json) |
| 04:33:19 | `trigger`: pre-registered controlled failure | [`record.json`](../data/js5/failure/2026-12-13T04-33-19Z/record.json), [claim C-08] |
| 21:17:31 | `propose`: the proposal that was later approved | [`P-20261213T211731Z.json`](../data/js5/proposals/P-20261213T211731Z.json), [claim C-01], [claim C-02] |
| 21:18:14 | independent checker on that proposal | [verification](../data/js5/verifications/c6d420b16a68/2026-12-13T21-18-14+00-00.json), [claim C-03] |
| 21:23:08 | owner `approve` at a terminal | [`decisions.jsonl`](../data/js5/decisions.jsonl), [claim C-04] |
| 21:31:22 | owner `decide refuse` on the planted posting (recovery) | [`decisions.jsonl`](../data/js5/decisions.jsonl), [claim C-08] |
| 21:36:07 | owner commits the isolated-trigger note (`f9ffec0`) | [ISOLATED_TRIGGER.md](../docs/js5/ISOLATED_TRIGGER.md), [claim C-09] |
| 21:36:22 | `trigger --isolated` | [`record.json`](../data/js5/failure/2026-12-13T21-36-22Z/record.json), [claim C-10] |
| 21:40:03 | owner `decide refuse` on the isolated failure proposal | [`decisions.jsonl`](../data/js5/decisions.jsonl), [claim C-10] |
| 21:52:24 | owner runs the full suite with a JUnit record | [`pytest.xml`](../data/js5/tests/pytest.xml), [claim C-11] |

## Deviations from the plan

- **Step 2 of the procedure** ("an isolated test fixture") was first run as a full-board plant at 04:33; the planted posting landed in the NOT REVIEWED queue. The isolated version ran later, after a dated note committed 15 seconds before it ([claim C-09]). Both results are kept; neither replaces the other ([premortem.md](premortem.md)).
- **Steps 11–13 of the procedure** are reported step by step in [premortem.md](premortem.md#procedure-steps), including what did not run.

## Stop conditions

The gate blocks approval (and records a gate REFUSE, DEFER or ESCALATE if `approve` is attempted) when any item of [APPROVAL.md §2](../APPROVAL.md#2-approval-predicate) fails. One such stop happened in this run: the isolated controlled failure ([claim C-10]). In the pre-registered failure the gate did not stop, because the stale posting was outside the proposal ([claim C-08]). See [gates.md](gates.md).
