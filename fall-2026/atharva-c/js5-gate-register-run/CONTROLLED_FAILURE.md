# Controlled failure — a stale shortlist presented as today's

## Prediction (written 2026-12-06, committed before the trigger and before today's live run)

**The failure I expect.** Someone (me, tired) takes the Nov 30 shortlist, which was built, verified and fingerprinted six days ago, and treats it as today's list. They put an old yes on it, or approve it again without looking. The agent's own checks will not object: `python3 -m agent.verify out/run-20261130-044309Z` re-derives every claim from the **same saved files**, so it will still say 123/123. Saved data cannot know it has gone stale.

**What I expect to be wrong today.** At least one of the 14 proposed items (both batches) is gone (404) or has different text. Basis: in the 6.4 days between Nov 23 and Nov 30, 5 of the 20 postings I checked were gone (`../js4-plan-evidence-memory/out/two-day-diff.md`). This is a prediction and it can fail. If all 14 are live and unchanged, I will say so, and the only thing that refuses the old list is the expiry.

**The independent check that should catch it.** P9, the recheck (`agent/recheck.py`): a fresh GET of each item's own API page, made **today**. It compares status and a hash of today's text with the proposal. It reads a different request, made at a different time, from what the proposal and `agent.verify` read. The expiry (P3) also refuses the old list, but expiry only knows the date. P9 is the check that knows **what** changed.

**The control.** The same recheck on today's freshly built proposal (batch 1), run right after today's board fetch, should find **0 gone and 0 changed**. If it finds changes on a list fetched minutes earlier, the check is noisy (for example the single-posting API formats text differently from the board list), and a catch on the old list proves nothing.

**The trigger (on purpose).** A **simulated** approval of the Nov 30 batch 1 (approver `atharva`, time Nov 30 05:10 UTC, `"simulated": true`, kept in `out/controlled-failure/`), presented to the gate today with `--accept-simulated`. That flag means the gate tests the staleness, not the approval's authenticity. Then I run the recheck of both Nov 30 batches (14 GETs) and ask the gate again.

**Recovery with review.** Do not edit the old list. Build a new proposal from today's live run, recheck it, and put batch 1 in front of a person (me) through `agent.approve`. Only that person's yes, on the new fingerprint, can produce an `APPROVED` batch.

---

## What happened

*Added after the trigger. Nothing below was known when the prediction above was committed.*
