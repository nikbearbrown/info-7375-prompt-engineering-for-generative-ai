# transfer-reflection — Final Project (nishant-u)

*Final project: see [Final project update (2026-12-18)](#final-project-update-2026-12-18) at the end. The sections before it are the JS5 record of 2026-12-12, kept as committed.*

Part of the ten-document packet. *Nishant U's text, 2026-12-12; record links added by Claude.*

## What I will hand to an agent more readily
I'll delegate more readily: test-first scaffolding and evidence bookkeeping (link checks, claim graphs, fingerprints). Claude Code wrote them reliably, and its own checks caught real problems (the replay-path bug, the unlogged refusal).

Records: JS4's FRICTIONAL.md, entry "2026-11-29 — The fresh-clone check found a replay bug", at commit `fb983140`; [CONTROLLED-FAILURE: "not written to"](../CONTROLLED-FAILURE.md#results-written-after-the-trigger).

## What I will keep practicing myself
I'll keep practicing myself: reading postings and judging fit. My approvals took about 5 minutes for 8 entries and leaned on summaries (A1).

Record: [audit-note: Findings and my judgments](audit-note.md#findings-and-my-judgments), A1.

## What decision remains human
The decision I keep: what reaches my list. Every approve, refuse and defer here was mine, and the gate is built so it stays that way.

Records: `approved/outcomes.jsonl`, `approved/decisions/`; [gates.md](gates.md).

## The decision: ship, narrow, defer, or stop
**NARROW** (Nishant U's decision, 2026-12-12).

I would rely on this agent tomorrow for watching boards and flagging what's new or gone, with evidence: the per-job 404 check caught a closed posting I had approved, and every claim carries a quote. I would not rely on it to decide which jobs are worth applying to. It kept a posting I had judged wrong (E7) and two weak ones (E9, E10), it never reached "defer" on its own, it can't see sponsorship (0 postings state it), and 8 of 8 shortlisted postings had no per-job check. Narrow means: the agent proposes and keeps evidence; I read every posting myself before it reaches my list.

*Correction note (Revised 2026-12-18 (final audit A9, Nishant U's verdict: genuine, revise)): the JS5 refusal of d-01 came from a fingerprint mismatch at apply (over-determined by `last_seen`), not from a per-job 404 check at apply; the 404 for faire 8610263002 came from the r7 run's checks ([gates.md](gates.md)). The sentence above is kept as written on 2026-12-12. The final project added a live per-job check at apply (CONTRACT-FINAL item 1).*

Records: [CONTROLLED-FAILURE: Results](../CONTROLLED-FAILURE.md#results-written-after-the-trigger) (faire:8610263002, 404); [EVALUATION: Disagreements](../EVALUATION.md#disagreements-stated-plainly); [CLAIMS: the orphan claim](../CLAIMS.md#the-orphan-claim-removed-by-narrowing) (8 of 8).

## Final project update (2026-12-18)

*Drafted by Claude Code on 2026-12-18 from the records, for Nishant U to review.*

The JS5 text above is Nishant U's from 2026-12-12 and stays as written.

### What I will hand to an agent more readily
"Re-checking postings and boards." (Nishant U, 2026-12-18)

### What I will keep practicing myself
"Reading postings myself and judging fit, and writing rules first." (Nishant U, 2026-12-18)

### What decision remains human
Approving the shortlist and judging fit. (Nishant U, 2026-12-18) Why: see [README: The driver's seat](../README.md#the-drivers-seat).

### Transfer (the held-out boards)
Facts: group A (Stitch Fix and Rent the Runway, 10 postings) agreed 10 of 10, all FILTER F1 rejects
([EVALUATION-FINAL.md](../EVALUATION-FINAL.md)).

### The decision: ship, narrow, defer, or stop
"NARROW: use it only for watching boards; I check every posting myself." (Nishant U, 2026-12-18)

Records that bear on it: [EVALUATION-FINAL.md](../EVALUATION-FINAL.md),
[DELIBERATE-FAILURES.md](../DELIBERATE-FAILURES.md), [CONTROLLED-FAILURE-FINAL.md](../CONTROLLED-FAILURE-FINAL.md)
(ran 2026-12-18: real trigger approved, failure shown SIMULATED; *Revised 2026-12-18 (final audit B1, Nishant U's verdict: genuine, revise). Before: "(not yet run)"*).
