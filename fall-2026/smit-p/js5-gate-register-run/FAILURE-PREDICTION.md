# Controlled failure — written before the run

**2026-12-03 · committed before the supervised run, before any proposal or approval exists.**

## Executive summary

Before running the agent, this file names one failure that is expected and the independent check
that should catch it. After the run, the failure will be triggered on purpose. The result, the
check's output and the reviewed recovery go in `CONTROLLED-FAILURE.md`. This file will not be edited.

## The predicted failure (Smit's choice, 2026-12-03)

**A stale yes.** Smit approves a shortlist. Afterwards the shortlist changes: one posting's details
are edited, or a posting is swapped in. The agent then tries to act on the **old** approval, as if
the yes covered the new list.

## The independent check that should catch it

`gate.verify()` recomputes the SHA-256 fingerprint **from the proposal file as it is at the moment
of use**, and compares it with the fingerprint stored in Smit's approval. It does not trust the
`fingerprint` field the proposal step wrote into the proposal. The check is independent of the step
that produced the shortlist: that step writes the proposal, while the check re-reads the file and
recomputes the fingerprint at use time.

"Acting" on a shortlist means the one thing this agent is allowed to do with an approved list: write
it into the person's private shortlist file (`src/use.py`). Nothing is applied for, emailed or sent.

## How it will be triggered (defined by Claude)

1. Smit reviews the real proposal and decides; his decision is recorded in `approval.json`.
2. A copy of the proposal has one posting changed (labeled as a deliberate trigger), and `use.py`
   is run against it with the old approval.
3. **Expected:** `use.py` refuses with `fingerprint mismatch`, and writes nothing.
4. **Recovery with review:** the agent rebuilds the proposal from the current data, which gives a new
   fingerprint. Smit reviews the new proposal and decides again. Only then can `use.py` succeed.

If the trigger turns out differently, CONTROLLED-FAILURE.md says so; this file is not edited.
