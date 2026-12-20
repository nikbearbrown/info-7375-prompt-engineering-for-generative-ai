# Plan — WorthLoop

**Date:** 2026-12-18

[Action-surface map](action-surface-map.md) → Plan → [Gates](gates.md)

This is the final-project view of the plan, not a new pre-build
prediction. The original plan and dated changes remain in
[PLAN.md](../PLAN.md), including A1 (notes after state acceptance)
and A2 (proposal step). The final additions are governed by
[FINAL_CONTRACT.md](../FINAL_CONTRACT.md).

## Steps, dependencies and evidence

| Step | Depends on | Output and condition needed before proceeding |
|---|---|---|
| Start | Config, latest state, gate policy | Valid board list and permitted paths; refuse invalid instructions before executing them |
| S1 Fetch | Start | Saved public responses or explicit failed-board records; fetch time and hash evidence |
| S2 Diff | S1, previous state | Board/id-based new, live and gone lists; failed boards do not erase memory; sealed ids excluded |
| S3 Filter | S2, fictional persona | FILTER v2 verdicts and ranked shortlist; no model call or unsupported skill assumption |
| S5 Evidence checks | S1–S3 | Liveness/claim evidence labels; lookup controls, source and time; unchecked or disputed if unresolved |
| S7 State | S2, S5 | Next state version accepted by stale-write check; prior seen ids preserved; rejected write documented |
| S9 Proposal | S3, S5, accepted S7 | New proposal tied to accepted version, observation scope and evidence; no proposal if state write fails |
| S6 Notes | S3, S5, accepted S7 | Append-only entries naming accepted state version; no notes appended after rejected write |
| S8 Report | Prior attempted steps | Run status, attempts, decisions, evidence and writes, including skipped or failed work |
| Packet | Selected proposal and claims file | One posting with field/value citations, source fingerprint, scope and labels |
| Human review | Packet, current persona and gate checks | Full fingerprint and typed decision; claim sentences checked beside source fields |
| Local handoff | Valid approval for the exact file | Recheck predicate. On pass, identical local copy and receipt; on failure, held receipt only |

S4, the old planned in-loop model step, was removed. One valid
execution order is S1 → S2 → S3 → S5 → S7 → S9 → S6 → S8.
The packet, approval and handoff commands happen separately at the
operator's direction, not automatically in the loop.

The edge conditions in [PLAN.md](../PLAN.md) §3 and amendments
are supported by [EVIDENCE_MATRIX.md](../EVIDENCE_MATRIX.md).
The two-writer run provides a live counterexample check:
[accepted writer](../review/two_writers_1_2026-12-14.txt) and
[stale writer](../review/two_writers_2_2026-12-14.txt).

## Stops and refusals

- Maximum five boards, ten list requests including retries, sixty
  seconds and twelve lookups. Do not start a lookup with less than
  ten seconds left. A lookup budget can leave liveness unchecked.
- A 404, bad shape, refused redirect or suspect empty response is
  recorded as a failure, not zero jobs. Transient errors have at
  most one permitted retry.
- A rejected state write ends incomplete; no proposal or notes
  from that rejected write. A crash after state acceptance but
  before notes may still leave notes incomplete.
- The loop reports finished, incomplete, budget-exhausted, error or
  refused. Finished with failures is not a claim that every board
  succeeded. See [GATE.md](../GATE.md) §1–§4 for the exit rules.
- A failed approval predicate or missing semantic review does not
  authorize handoff. A blank required reading defers; an escalated
  address requires another person's judgment. No step sends an
  application.

## Evaluation and review path

The evaluation is separate from the live loop: seal the held-out
set, commit hand-label hashes and the judge prompt before verdicts,
run rules and collect external judge replies, validate replies,
reveal labels, rebuild and report both arms with denominators.
Development cases remain separate. See [SEAL.md](../SEAL.md),
[FINAL_CONTRACT.md](../FINAL_CONTRACT.md) §5–§6 and
[held-out report](../eval/final/report.md).

Predictions preceded the recorded runs in
[PREDICTIONS.md](../PREDICTIONS.md). The next control in this chain
is the [human gate](gates.md).
