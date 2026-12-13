# Controlled failure: predicted before it was triggered (written 2026-12-13)

Written by Claude for Vrajesh to review. Nothing below has been triggered when this file is committed; the commit that adds it precedes the commit that adds the result.

## The failure I expect

**A stale listing is presented as current, so the shortlist contains postings that no longer exist, and the person who approves cannot see that from the shortlist.**

How it will be produced (on purpose): the proposal is built from the saved **2026-11-01 snapshot** (SEEDED: byte-identical to JS2's live fetch of that day, 42 days old today) but stamped with today's date as if it were fresh. The approval record is created by a script call that **stands in for** Vrajesh's approval; no real approval is given in this experiment.

## Why I expect it to happen

JS4 measured it: of 3,068 postings listed on 2026-11-01, 928 (30%) were gone or unconfirmed 34 days later, and every one of the 10 sampled absent postings answered 404. A top-10 shortlist from that snapshot should therefore contain several dead postings. I have not looked up any of these 10, so the number is a prediction: **I expect 2 to 4 of the 10 to answer 404.**

## The independent check that should catch it

`gate/recheck.py`: a live GET to each posting's own single-posting endpoint (Greenhouse or Lever), answering HTTP 404 for a dead one. It does not read the generator's listing or memory. The gate's answer should then be **REFUSED**, naming each dead posting ("gone: the board's own endpoint answered HTTP 404").
Ashby postings in the top 10 (no endpoint) should come back "not rechecked" and, being unaccepted, defer; **REFUSED outranks DEFERRED**, so the answer should still be REFUSED if any dead posting is found.

## What would count as the check failing (so the experiment can embarrass me)

- every item returns 200 (no dead posting found): the failure did not occur in this sample, and I would say so rather than plant one;
- a dead posting is reported live;
- the gate answers APPROVED while any posting is gone.

## Recovery I intend (for Vrajesh to review before it counts)

1. Read the REFUSED reasons; do not retry the same proposal.
2. Build a **new** proposal without the gone items (a new fingerprint), and show that the old approval no longer covers it.
3. A **new** approval is required for the new proposal (in this experiment, again a stand-in call), then the live recheck of the remaining items, then the decision.
4. The decision to accept the recovery is Vrajesh's. Until he writes that in `FRICTIONAL.md`, the recovery is "proposed by Claude", not "reviewed".
