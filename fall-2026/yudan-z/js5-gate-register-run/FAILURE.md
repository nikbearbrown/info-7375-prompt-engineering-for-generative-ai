# FAILURE — the controlled failure, predicted before the run

Yudan Zhou (@yudanzhou) · INFO 7375 · 2026-12-13

Sections 1–3 were written **before** the gate code and before any JS5 run; the commit that adds this file comes first. Section 4 is filled in only after the failure was triggered.

## 1. The failure I expect

**A dead posting reaches an approved shortlist because the proposal trusted memory.**

Memory says a posting is `listed` because it was in the listing the last time we looked (JS4 showed this exactly: four Databricks postings were `listed` in memory v1 and returned 404 on 2026-12-05). If the proposal is built from memory instead of from today's board, the reviewer approves a job that no longer exists. Mira would spend time on it, or worse, the approval would make it look checked.

## 2. The independent check that should catch it

**A per-posting lookup at proposal time**: the posting's own URL (`/v1/boards/{b}/jobs/{id}` for Greenhouse, `/v0/postings/{b}/{id}` for Lever) must return 200. It is independent of what made the claim "listed":
- the claim comes from **memory** (an old listing); the check asks the board **now**;
- it uses a **different endpoint** from the listing;
- it is a different code path (`agent/gate.py`, not the worker's parser).

It cannot help for Ashby, which has no per-posting endpoint here; Ashby items are labelled `listing-only`.

## 3. How I will trigger it on purpose

1. Build a proposal with `--from-memory` (the wrong way, kept only for this test), from memory as it stood before today's run, so it contains postings memory still calls `listed`.
2. Add, on purpose, one posting known to be dead: `greenhouse/databricks/6866549002` (404 on 2026-12-05), presented as `listed`. This makes the failure certain to occur; it is **seeded**, and labelled so.
3. Run the gate's item rules on that proposal.

**Expected:** the lookup returns 404 for the seeded posting (and for any other posting that died since 2026-12-05); the gate answers **REFUSED**, naming each dead item; nothing is approved.

**Recovery, with review:** rebuild the proposal from today's live listings (the right way); its fingerprint differs; I review the new items and decide on it myself. The refused proposal and its record are kept.

## 4. What happened

Triggered 2026-12-13 20:49:39–20:49:49 UTC. Raw output: `runs/terminal/controlled-failure.txt`; the proposal `runs/day3-live-20261213/proposal-from-memory.json`; the check `runs/day3-live-20261213/gate-check-proposal-from-memory-2026-12-13T204949Z.json`.

**The failure happened as predicted.** `propose --from-memory runs/state/history/memory-v2.json --seed-dead greenhouse/databricks/6866549002` built a proposal of 10 items, every one marked `memory listed`, with the seeded dead posting first. Nothing in the proposal step noticed.

**The independent check caught it.** `check --recheck` looked up each Greenhouse and Lever item at its own URL:

| Item | Lookup | Result |
|---|---|---|
| `greenhouse/databricks/6866549002` (seeded) | **404** | failing item: "own URL returned 404: dead or unreachable" |
| 7 other Greenhouse/Lever items | 200 | pass |
| 2 Ramp items (Ashby) | none possible | failing item: "liveness not verified today" |

Verdict: **REFUSED**, with two reasons: P4 (not built from today's live run) and P6 (3 items fail).

**What I must be honest about.**
- The failure is **seeded**: no posting other than the one I planted had died between 2026-12-05 and today among these 10. The lookup found exactly the planted one.
- The seeded posting would also have been refused for other reasons (it is in Amsterdam and filter v4 rejects it). So in this run the lookup was **not the only** rule that caught it. The case where liveness is the only failing rule — a posting that is fine in every way but died after approval — is shown by the unit test `test_recheck_catches_posting_that_died_after_approval`, with a faked 404, not by a live run.
- P4 alone would have refused the whole proposal. I kept the lookup anyway, because it names **which** items are dead.

**Recovery, with review.** The proposal was rebuilt the right way, from today's live listings (`runs/day3-live-20261213/proposal.json`, fingerprint `a5243cb6…`, built 20:48 UTC, before the trigger). Its fingerprint differs from the failed one (`ca041e5b…`). I reviewed its 10 items myself and decided at 21:02:34 UTC: **refuse**. Items 1 (degree mismatch), 4 (role mismatch) and 9 (application deadline passed on 2026-12-11) are not suitable; I judged items 2, 3, 5, 6, 7, 8 and 10 acceptable. The record is `runs/approvals/day3-live-20261213-a5243cb60dc5-2026-12-13T210234Z.json`.

**What the recovery exposed.** Item 9 was **live** (its URL returned 200) but **closed**: its text says applications closed on 2026-12-11. The liveness check answers "does the page exist?", not "can Mira still apply?". That is a gap in my item rules, found by my review, not by any check.
