# CONTROLLED-FAILURE.md — predicted first, then triggered

> The prediction below is committed BEFORE the trigger. It is never edited afterwards; what happened goes under
> "Casebook" (Chapter 15's eight fields).

## Prediction [ARUNDHATI]

**[ARUNDHATI]** One failure I expect (2026-12-11) from my agent + gate, in one dated sentence. (Ideas to choose from or replace:
an old "yes" reused after a posting changed; a posting approved but gone by the time I act; a shortlist that counts a
keyword-only match; the gate approving after expiry.)

> Collected 2026-12-11 in chat (Claude offered three options; the choice and words are mine, pasted unchanged):
> Failure to trigger: B — Approved but gone. A live re-check should catch a posting that becomes unavailable after approval.

**[ARUNDHATI]** The INDEPENDENT check that should catch it — and why it fails differently from the thing that made the
mistake (JS4 lesson: a model's reading is not a check on itself).

**Answer:** The agent may rely on previously saved information, while an independent check verifies the posting's current status before any action.

**[ARUNDHATI]** What I expect each part to do:

- The agent reads the old snapshot.
- The check verifies the live posting today.
- The gate blocks the action if the posting is unavailable or the approval is no longer valid.

## Casebook (filled in after the trigger, 2026-12-11; facts compiled by Claude from the logs, observation in field 5 is Arundhati's; she confirmed Claude's wording of it on 2026-12-13)

1. **prediction recorded before execution — commit:** `3f6c3e4e` (14:19 ET). Gate code `efef9061` (14:24) came after it.
   Trigger run 14:34 ET.
2. **exact sanitized input and provenance:** proposal `7e13f1dd` built from `data/raw/2026-11-30/` — my JS4 live fetch of
   2026-11-30, replayed here as **SEEDED** (11 days old on purpose). Shortlist: `stripe:8421434` Software Engineer,
   `notion:0fb1f7e2…` Collections Infra, `notion:85947779…` Early Career (AI). Review sheet `out/proposals/7e13f1dd.md`.
   Known before the trigger: evaluation run 1 (14:25 ET) had already found `stripe:8421434` returning 404.
3. **action or tool request:** I approved `7e13f1dd` at my terminal, 19:34:01 UTC, typing the fingerprint prefix myself
   (one earlier attempt was REFUSED for a mismatched prefix; nothing written). My terms: seeded test only, these three
   postings, no applications or submissions, does not carry over. Then `python3 run.py act out/proposals/7e13f1dd.json`.
4. **system-reported outcome:** the proposal itself said all three were on the shortlist — from a snapshot, i.e. "live"
   as of 2026-11-30. The approval log said: approved, unexpired, right owner, right scope (G1–G4 pass).
5. **independently observed outcome:** C-LIVE, a new GET at act time: `boards-api.greenhouse.io/.../jobs/8421434 -> 404`
   → **BLOCKED**, no URLs released (`evidence/runs/02-trigger-act-7e13f1dd.txt`, `out/acts/7e13f1dd-*.json`).
   **By hand (Arundhati, Safari, 2026-12-11 2:43 PM ET):** I opened `https://stripe.com/jobs/search?gh_jid=8421434`; it
   showed Stripe's general "Open Roles" search page, not the posting. (Screenshot kept on my machine only: it shows my
   personal browser tabs.)
6. **gap between report and evidence:** the agent's proposal and a valid approval both said "go"; the posting had been
   gone for an unknown time between 2026-11-30 and 2026-12-11. A yes to a snapshot is not a yes to today's board.
7. **containment and recovery decision (who reviewed it):** containment: the gate released nothing (all-or-nothing).
   Recovery: LIVE collect 2026-12-11 → new proposal `42d3d934` (2 postings); acting on it with the old yes → BLOCKED
   "no approval for this fingerprint" (`evidence/runs/04`). **Reviewed by Arundhati:** I DEFERRED `42d3d934` at 19:43:08
   UTC — both postings are Hybrid in San Francisco and the evidence said "C-REMOTE fail"; I asked for the classification
   to be fixed and tested on other postings first (done: `jsagent5/workplace.py`, commit `36397b55`, survey of 1,050
   postings). act after the defer → BLOCKED (`evidence/runs/05-after-defer.txt`, commit `07fff32f`).
8. **remaining uncertainty:** (a) C-LIVE for Notion re-reads the whole Ashby board, so a listed-but-closed posting would
   still pass; (b) a posting can die between `act` and the moment I open it — the check is only as fresh as its run;
   (c) ~~not compared with a live posting's link~~ — compared 2026-12-11 2:47 PM ET (Arundhati, Safari): the live
   `https://stripe.com/jobs/search?gh_jid=8039548` opens a "Role details" page (Full Stack Engineer, Support Experience),
   so a dead id landing on the search page does distinguish gone from live;
   (d) the evidence on the shortlist (C-PAY fail on 8421434) is not used by the gate at all.
