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

## Results (appended after the run)

*(Filled in from the actual run.)*
