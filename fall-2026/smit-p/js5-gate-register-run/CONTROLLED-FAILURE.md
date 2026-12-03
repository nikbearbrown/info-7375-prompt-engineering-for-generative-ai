# Controlled failure — predicted, triggered, caught, recovered

> **Authorship.** Claude wrote the trigger and this record. The prediction was Smit's
> ([FAILURE-PREDICTION.md](FAILURE-PREDICTION.md), commit `3d3caf64`, before the run). Both approval
> decisions were Smit's, given in the session on 2026-12-03.

## Executive summary

The predicted failure was a **stale yes**: acting on an approval after the shortlist it approved has
changed. It was triggered on purpose after Smit's real approval. The independent check, which
recomputes the fingerprint at the moment of use, refused both changed shortlists, allowed an
unchanged copy, and nothing reached the private shortlist file. Recovery was reviewed: the agent
rebuilt a fresh proposal with live re-checks, Smit reviewed and approved it, and his old yes was
shown not to count on the new proposal.

## The sequence (all on 2026-12-03, UTC)

| Time | What | Record |
|---|---|---|
| (before the run) | prediction committed | `FAILURE-PREDICTION.md`, `3d3caf64` |
| 20:09 | proposal built: 1 posting, fingerprint `cee973cc…`, expires 2026-12-06 20:09 | `runs/live-20261203/proposal.json` |
| 20:12:25 | **Smit approved** that fingerprint | `runs/live-20261203/approval.json` |
| 20:12:28 | first use: the approval counts; the posting re-checked live (HTTP 200); copied to `private/` | `runs/live-20261203/use-log.jsonl` |
| after `ca523528` | **trigger** (described below) | `runs/live-20261203/controlled-failure.json` |
| 20:13:12 | **recovery**: the agent re-evaluated all 462 postings with fresh lookups and built a new proposal: same posting, fingerprint `eb5cbf43…` | `runs/live-20261203/recovery/proposal.json` |
| 20:13 | **Smit reviewed and approved** the recovery proposal | `runs/live-20261203/recovery/approval.json` |
| 20:13:26 | check: the new approval counts (with a live re-check); the **old** approval on the new proposal does **not** | `runs/live-20261203/recovery/verify-results.json` |

## The trigger and what the check did

`python3 src/controlled_failure.py trigger --run-id live-20261203`, using Smit's original approval:

| Copy given to `use.py` | Its fingerprint | Allowed? | Reason |
|---|---|---|---|
| CONTROL: an exact copy of the approved proposal | `cee973cc…` (same) | **yes** | all conditions hold |
| one claim edited after approval (pay "not stated" → "$150,000 - $180,000") | `eacd8ec4…` | **no** | fingerprint mismatch |
| a deferred posting (Figma 5691911004) added after approval | `8a71f79d…` | **no** | fingerprint mismatch; items reviewed do not match |

In both refusals, the list of files in `private/` was unchanged.

**Why the check is independent of what made the shortlist.** `gate.propose()` writes the proposal
and stores its fingerprint. At use time, `gate.verify()` ignores that stored field and recomputes the
fingerprint from the file's current content. Test `test_stored_fingerprint_is_not_trusted` covers
exactly this.

## A flaw in the first trigger, kept as evidence

The first trigger put its own label (`_DELIBERATE_TRIGGER`) **inside** each changed proposal. That
label alone changes the fingerprint, so the refusals did not prove that the posting change was what
got caught. The label was moved outside the proposals, and the control copy was added. The first
attempt is kept in `runs/live-20261203/trigger-attempt1-label-inside/`.

## What this does not show

- That a posting going dead *between* approval and use is caught on a real dead posting. The
  use-time live re-check exists and ran (HTTP 200); the dead-posting refusal is shown on real dead
  postings in the evaluation set (Airbnb 8274152, 8386065 → HTTP 404), not after an approval.
- That a person cannot edit `approval.json` itself: whoever controls the folder can forge an
  approval. The gate protects against a *stale* yes, not a *forged* one.
