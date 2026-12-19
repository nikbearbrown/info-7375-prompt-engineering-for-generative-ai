# Controlled failure — predicted before the run

**Prediction written:** 2026-12-13, before any JS5 code and before the run. The prediction section below is never edited after the run; the results are appended underneath.

## The prediction

- **The failure I expect:** a shortlist built from **stale data** will contain postings that are **dead today**. If the agent acted on an approval of that stale shortlist, it would recommend jobs that no longer exist. That's JS4's "fresh is not true", now at the moment of acting.
- **How I'll trigger it, on purpose:**
  1. Build a proposal from the **saved JS4 day-2 collection** (`../js4-plan-evidence-memory/runs/20261207T033102Z/`, fetched live on 2026-12-06, six days earlier). It's labeled **REPLAYED / stale on purpose**.
  2. **Simulate an approval** of it, labeled **TEST APPROVAL, not a human decision**. It exists only to show the gate's behaviour and can never count as a real approval: the gate refuses channel `test`, and the test runs against an isolated `approvals/` folder.
  3. Then try to **act** on it today.
- **The independent check that should catch it:** **APPROVAL.md §2.5**, a liveness lookup of every approved item against a **fresh live listing** fetched today.
  - **Why it's independent:** it doesn't read the proposal's own "live" claims, or the agent's memory. It looks each id up in today's raw response from the source.
- **What I expect to see:**
  1. at least one item from the Dec 6 shortlist is absent from today's listing;
  2. the gate answers **refuse**, naming the dead item(s), and the **whole** approval stops counting;
  3. nothing is acted on.
- **The recovery I'll do, with review:** re-run the agent on **today's live** collection, which builds a new proposal with a new fingerprint. **Aditya reviews it item by item** (at most 10) and approves, refuses, defers or escalates each item. The gate then checks that approval against a fresh listing before anything counts.
- **What would mean my prediction was wrong:** every Dec 6 shortlisted posting is still live today. Then the check can't be *shown* catching it, and I'll say so rather than invent a dead posting.

## Results (appended after the run, 2026-12-13)

**Attempt 1: the prediction was not triggered.**
- 19:25 EST, `runs/controlled-failure-attempt1/`.
- The stale proposal held the **7** postings that were new on Dec 6. **All 7 were still live** in a fresh listing.
- The gate refused only because the approval was a test record. **The failure I predicted didn't happen**, and I didn't invent a dead posting.
- This attempt ran under the version of `controlled_failure.py` in commit `8c2b8c8a`. That code was later removed from the script (audit finding 4), so the shape of `result.json` differs from attempt 2. Its `stale_proposal` field names `runs/controlled-failure/…`, the folder's name before it was renamed to `controlled-failure-attempt1`.

**Attempt 2: triggered, and observed.**
- 19:25 EST, `runs/controlled-failure-attempt2/result.json`.
- **The stale proposal was enlarged after the prediction failed** (audit finding 4, judged genuine). It now held the **full** Dec 6 shortlist: 65 postings in 7 batches, every batch tested, nothing cherry-picked.
- The fresh listing (fetched 19:25) showed **6 dead postings** in 4 batches, for example "Product Manager, Global Payouts", "Product Manager, Treasury for Platforms" and "Product Manager, Safe Access" (which Aditya had labeled Y in JS3).
- The gate named them: "approved posting(s) dead in today's fresh listing … the whole approval stops counting".

**What the audit showed about this check (finding 4, judged genuine):**
- **It isn't isolated.** Every test approval also failed on channel `test`, so the dead-posting reason never decided the outcome *alone*. The per-batch `dead` lists show it firing, but not as the only cause.
- **It shares code with what it checks.** The same `collect` and `ats.parse` build both the proposal and the fresh listing, so a parser bug would hit both.
- **A failed board used to look "dead".** Fixed in gate v2: a board missing from the fresh listing now means **defer (liveness unknown)**, not dead (`tests/test_gate_v2.py`).

**The reviewed recovery:**
- **The first recovery proposal** (`runs/20261214T002429Z`, collected at 19:24) was built **before** the failure attempts (19:25), so it wasn't a response to them (audit finding 4).
- **The real recovery came after the failure and the audit:**
  - gate v2;
  - a **fresh** collection at 19:37 (`runs/20261214T003751Z`);
  - Aditya reviewed all 6 items at 19:40 (1 refuse, 2 defer, 3–6 escalate);
  - the gate refused to approve anything, because no item was approvable while escalated;
  - **nothing was acted on.**
