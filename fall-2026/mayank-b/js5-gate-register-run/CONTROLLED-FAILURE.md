# Controlled failure: a stale approval (F1)

Casebook entry in the eight parts of Ch15 L182-189. Written by Claude Code on 2026-12-10 from the run files; every number links to its record.

## 1. Prediction, recorded before execution
- **Locked at JS5-CP1 (`58b2c9e4`)**, before any gate code and before any JS5 run.
- **Sources:** [notes/F1-PREDICTION.md](notes/F1-PREDICTION.md) and [APPROVAL.md §9](APPROVAL.md). Chosen by Mayank (F1 ★A).
- **The prediction:** "If I approve a shortlist built from the saved 2026-11-30 data, at least one posting on it will be dead or changed today. The proposal builder reads the cache and would report every item as live. The gate's fresh fetch at the effect boundary must refuse the old yes and show the changed fields."

## 2. Exact input and provenance
- **Proposal:** `P-20261210T092014Z-replay` ([proposals/P-20261210T092014Z-replay.json](proposals/P-20261210T092014Z-replay.json), [review sheet](proposals/P-20261210T092014Z-replay.review.md)).
- **Built from:** REPLAYED board lists from JS4's day-2 LIVE run, `../js4-plan-evidence-memory/runs/2026-11-30T10-28-55Z-day2-live-p1/*/raw/`. Their SHA-256 values are in [runs/2026-12-10T09-20-14Z-f1-stale-replay/trace.json](runs/2026-12-10T09-20-14Z-f1-stale-replay/trace.json).
- **Contents:**
  - 945 postings evaluated;
  - 63 kept: 10 for review and 53 queued (not covered by an approval);
  - fingerprint `a2082777892b0065830d994c5ff39d885ab1189a102be038928ddf9ef5f0bbac`.
- **The builder's claim:** it marked all 63 as `status: live`, because they were on the cached list.

## 3. Action requested
- **Approval:** Mayank approved the proposal knowingly, as the trigger, by running `js5.py decide … --confirm a2082777892b` in his own terminal at 2026-12-10T09:39:38Z.
- **Records:** [decisions/D-20261210T093938Z-8216816a.json](decisions/D-20261210T093938Z-8216816a.json) (`recorded_by: "Mayank Bhadrasen (terminal)"`) and [notes/f1-chat-2026-12-10.txt](notes/f1-chat-2026-12-10.txt). The decision was committed before execution (JS5-CP4 `0be3c184`).
- **Then the effect-boundary step ran:** `python3 -I js5.py execute --decision D-20261210T093938Z-8216816a --label f1-execute-stale`.

## 4. What the system reported
- **Proposal and review sheet:** "63 keep", every listed item `live`.
- **Review sheet header:** "REPLAYED from JS4 day-2 LIVE run 2026-11-30T10-28-55Z".

## 5. Independently observed outcome
Source: [runs/2026-12-10T09-41-32Z-f1-execute-stale/execute.json](runs/2026-12-10T09-41-32Z-f1-execute-stale/execute.json), 2026-12-10T09:41:32Z.
- **Requests:** 63 per-posting requests to the live Greenhouse endpoint, made by `src/js5/fresh.py`. That is a different endpoint and a different parser from the builder's.
- **Result: REFUSED**, with the reason "fingerprint mismatch: the proposal changed since it was approved". Every one of the 63 listed postings differed in at least one field:
  - **9 dead** (HTTP 404): 5161402008, 5182605008, 5196852008, 5320469008, 5459098008, 5418610008, 5446657008, 5448481008, 5450099008;
  - **3 title changes**, for example 4973067008 "Pre-training Data Infrastructure Engineer" became "Data Infra Engineer, Pretraining";
  - **3 text changes**, from the same postings (all three title changes also changed the text; corrected 2026-12-13, review finding 4);
  - **1 location change**: 5455618008 added "Boston, MA";
  - **50 timestamp-only changes**, where only `updated` moved. **49 of them carry the same timestamp, `2026-12-01T13:29:50-05:00`**, which suggests one bulk update on Anthropic's side.
- **No file was written.** `shortlist/` is empty after the run (the folder existed, empty, from setup).
- **The decision was not consumed.** `state/consumed/D-20261210T093938Z-8216816a` does not exist, because the predicate failed before the consume step.

## 6. Gap between the report and the evidence
- **The builder said:** 63 live postings.
- **The evidence showed:** 9 were dead, and 4 had changed in ways a reader would care about (title, text or location).
- **A second gap, found by this run and not predicted:** **all 10 reviewed items changed only their timestamp.** Every material change was in the 53 queued postings, which the approval never covered.
- **What that means:**
  - For the items Mayank actually approved, the refusal was caused by a timestamp, not by anything he would have read differently.
  - The gate binds `updated` as a content field. Ch13 L193-199 says "Add the identities whose change should force reconsideration and no others".
  - This is a design question for Mayank (§7), not something to settle quietly.

## 7. Containment and recovery decision
- **Containment:** automatic. Nothing was written, and the decision remains unconsumed and still unexpired (expires 2026-12-11T09:39:38Z). It can never pass, because its fingerprint will not match again.
- **Recovery (F1, chosen by Mayank):** rebuild the proposal from a fresh LIVE fetch, Mayank reviews the new sheet, and a new decision goes through the same gate. This is not a retry of the old approval. See §9.
- **Reopened design decision:** should `updated` stay in the fingerprint? It waits for Mayank and is recorded in [notes/PROGRESS.md](notes/PROGRESS.md).

## 8. Remaining uncertainty
- **Liveness depends on the board.** The check believes the board API about liveness. Mayank checks that by opening one dead URL (5161402008) in a browser; result: _pending_.
- **Text hashing is shared.** The builder and the check both use `html_to_text` + `norm` before hashing, so a normalization bug would be invisible to both.
- **No real-world failure was seen.** The 9 dead postings were in the queue, not in the approved 10. No approved posting was dead today.

## 9. Recovery run
- **Mayank's two fixes**, at JS5-CP5 ([APPROVAL.md §12 change 1](APPROVAL.md)): the H-1B patterns, and Notion's city names.
- **The revised decision** ([§12 change 2](APPROVAL.md)): a timestamp-only change no longer voids an approval. It came from §6 of this record.
- **The fresh LIVE proposal:** `P-20261210T094826Z-2`, built from run `2026-12-10T09-48-26Z-recovery-live-2`. It evaluated 909 postings and kept 71: 10 for review and 61 queued. Fingerprint `3d0134e9ef4e…`.
- **Superseded:** an earlier live build from before change 2, `P-20261210T094409Z-live`, never decided.
- **Mayank's review and decision.**
  - He approved it in his own terminal at 2026-12-10T10:03:33Z, about 15 minutes after it was built. His own account (2026-12-13): "I didnt time it and pasted it", "I skimmed through the listings", "i did review the sheets but not all the times". The decision file's `how` text ("after reading the review sheet") was part of the command Claude Code offered him, so it is not his statement *(revised 2026-12-13 after review finding 2, Mayank's call)*. The record is [decisions/D-20261210T100333Z-cfcc24f7.json](decisions/D-20261210T100333Z-cfcc24f7.json), committed before execution (JS5-CP6 `c1004fc1`).
  - The review time is roughly what the attention budget assumes: about 20 minutes for 10 items. It was inferred from two timestamps, not measured.
- **Execute (independent check):** [runs/2026-12-10T10-03-49Z-recovery-execute/execute.json](runs/2026-12-10T10-03-49Z-recovery-execute/execute.json), 10:03:49Z.
  - 62 fresh requests: 61 Greenhouse per-posting, plus 1 Ashby list for the 10 Notion postings. All were HTTP 200.
  - 0 changes; the fresh fingerprint equals the approved one.
  - **WRITTEN:** [shortlist/approved-2026-12-10.json](shortlist/approved-2026-12-10.json), with 10 approved items, 61 `queued_not_reviewed` and 1 held. The decision was consumed (`state/consumed/D-20261210T100333Z-cfcc24f7`, which is committed to the repository since JS5-CP7b, so single use survives a clone) *(revised 2026-12-13 after review finding 10, Mayank's call)*.
- **Second use of the same real decision:** [runs/2026-12-10T10-04-07Z-replay-attempt/execute.json](runs/2026-12-10T10-04-07Z-replay-attempt/execute.json): **REFUSED**, "already used: an approval authorizes one write".
  - Finding: the refusal came only after 62 network requests. The cheap checks (used, expired, revoked) run after the fresh fetch, so they do not save the requests. Recorded, not changed.

## 10. Re-run under the final gate (2026-12-14, after submission; review finding 4)
- **Command:** `python3 -I js5.py check --proposal P-20261210T092014Z-replay --label f1-recheck-final-gate`. It runs the effect-boundary fresh check with no decision and no write. 63 LIVE requests.
- **Result** ([runs/2026-12-14T04-33-03Z-f1-recheck-final-gate/check.json](runs/2026-12-14T04-33-03Z-f1-recheck-final-gate/check.json)):
  - the fingerprint still differs, so the F1 approval would still be refused;
  - **0 changed fields on the 10 approved items**;
  - all 71 changes on fields the proposal bound are on queued postings (12 now dead, 15 title, 13 location, 15 text changes) or are scope hashes (four config/code files changed since 2026-11-30).
- **What this settles:** finding 4 was right. Under the final gate, the stale approval is refused because of the unapproved queue and the scope, not because anything Mayank approved changed. Whether the queue should bind an approval of only the top items is now an open design question for Mayank.

