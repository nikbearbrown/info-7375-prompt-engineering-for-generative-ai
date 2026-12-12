# Report: Job-Search Agent 5, the supervised run of 2026-12-11

Version 2. Claude Code drafted version 0 from the saved records on 2026-12-11 and froze it (`e5d13aaa`; a byte-identical copy is `claims/REPORT-v0.md`). Tracing its 45 claims to their records found 2 with no record and 6 that their records did not state. Version 1 removed the orphan claim, corrected the others, and added what happened after v0: R6, the recheck and the recovery. A read-only review of v1 then found claims that were wrong or broader than their records. This version corrects those the student ruled genuine (`packet/audit-note.md`); v1 is kept, byte for byte, as `claims/REPORT-v1.txt` (a .txt, so its relative links are not read from `claims/`). [CLAIMS.md](CLAIMS.md) lists each change and its reason; `claims/graph.json` traces every claim below. Times are EST, from each log's own date lines; where a record holds only UTC, the time is quoted as the record has it.

## What ran

The student approved every request below in writing beforehand, for its run ID and its request cap (`approvals/APPROVALS.md`).

- R3, `2026-12-11-live-1`, 09:42:38 to 09:42:40: three board requests, each answered HTTP 200. Anthropic listed 707 postings, Databricks 809 and Linear 31: 1,547 in all. The run ended "incomplete" on purpose: no approval was given to save the memory, so the memory file, `state/state.json`, was not written.
- R4, `2026-12-11-lookups-1`, 09:43:15 to 09:43:46: 32 lookups, each at one posting's own address. The 2 controls, postings the capture still listed, answered 200 and named themselves. The 30 postings that the replay memory remembered and the capture no longer listed each answered 404. That memory, `replay/state/state.json`, holds two runs, `SEEDED-1-2026-11-08` and `SEEDED-2-2026-11-24`, both labelled SEEDED.
- R5, `2026-12-11-shortlist-1`, from 11:27:38 (its trace runs from 2026-12-11T16:27:38Z to 2026-12-11T16:27:46Z): the 8 postings of the queue's first batch, each looked up at its own address. All 8 answered 200 and named the planned posting.
- R6, `2026-12-11-recheck-1`, 16:06:44 to 16:06:51: the same 8 addresses as R5, in the same order, rechecked once. Its trace starts at 2026-12-11T21:06:44Z, more than 3 hours after the gate decision at 2026-12-11T16:37:09Z, as the approval required. All 8 answered 200 again, each naming the planned posting.
- R1 and R2, approved for 2026-12-10, did not run: the student's failure prediction had not arrived, and no request was to run before it.

## What the agent decided

The challenge set is 12 postings that the student labelled keep or skip before this run's verdicts: the labels were saved at 10:52:22 and the screen ran at 10:56:08. Two things on record could have shaped the labels: JS3's audit of the Nov 24 capture (`audit/v0.1/`) already held the v0.1 filter's verdicts on 10 of the 12, and the candidate sheet's appendix gave the group each posting was picked for, which all 12 labels match. The student says they opened neither before labelling (`packet/audit-note.md`). The agent skipped 8 of the 12 (66.7%) and escalated the other 4 to the student. It kept no posting the student labelled skip, and skipped none the student labelled keep.

The filter alone, the student's JS3 filter in its v0.2 form, kept 5 of the 12, and the student had labelled 3 of those 5 skip. The checks added in JS5 skipped one of the three and escalated the other two on hedged sponsorship wording. For E01, the one skipped, the agent's reason is "authorization mismatch (citizen-or-clearance)": the posting says U.S. citizenship and eligibility for a U.S. government secret clearance are required.

Over the whole run the agent held 1,830 postings: the 1,547 the capture listed, and the remembered postings that today's capture no longer lists, 30 of them looked up and 253 not. It skipped 1,547 (84.5%), escalated 29, deferred 253 and kept 1. The 253 deferred postings are remembered ones that were not looked up.

## The gate

The 30 postings of the capture that the agent did not skip, 29 escalated and 1 kept, form the queue, in the filter's rank order, in 4 batches of up to 8 (`proposals/queue-2026-12-11-live-1.json`).

- Proposal P-2026-12-11-1 put the first batch of 8 to the gate. Seven of the 8 carry hedged sponsorship wording, which the gate always escalates. The gate's check at 11:30:56 escalated it. The student approved it (D-2026-12-11-1, decided at 2026-12-11T16:37:02Z), and the gate escalated it again: an approval cannot override hedged wording. Nothing was published.
- Proposal P-2026-12-11-2 put the batch's eighth posting to the gate alone: Databricks 8546367002, AI Engineer – Forward Deployed Engineering (AI FDE), in the United States, paying $182,000 — $250,208 USD, and silent about sponsorship. The student approved it and acknowledged the silence (D-2026-12-11-2, decided at 2026-12-11T16:37:09Z). The gate approved it and published `approved/P-2026-12-11-2.md`, once.
- A second decision under the ID D-2026-12-11-2, a refusal, was turned away: a decision ID is single-use, and the approval stood.

The one approved posting had a successful lookup within the approval window: it answered 200 at its own address at 2026-12-11T16:27:45Z, and the decision at 2026-12-11T16:37:09Z came inside the 6-hour limit.

The recheck receipts compare R6 with both proposals (`proposals/rechecks/`). Every posting in both came back unchanged: open, naming itself, with the content hash the decisions were made on. The approved posting answered at 2026-12-11T21:06:51Z, so no revised proposal goes back to the student.

## The controlled failure

Before any live request, the student predicted (`failure/PREDICTION.md`, committed at 09:42:07) that the shortlist "can mark a posting as open when it picks up a valid HTTP 200 response for a different posting", and that comparing the planned ID with the ID inside the saved answer would catch it.

At 11:44:15 the failure was triggered on purpose, in a labelled copy of R5 (`failure/planted/`). The saved answer for Databricks 8546367002 was replaced by R4's answer for Databricks 8324875002, the trace was given that answer's SHA-256, and the trigger left the record's outcome as open. The agent's own lookup would not have written that outcome: it records a 200 answer that names another posting as unverified. What the planted record tests is a change made after the run to a saved answer and its trace together: the proposal's liveness check reads the trace's outcome and does not reopen the saved answer. The lookup check (`checks/lookup_check.py`, which imports nothing from the agent) flagged the record, named both postings, and failed with exit 1. The same check passes R4 (32 records), R5 (8) and R6 (8). The gate did not catch the planted record: it deferred that proposal only because no decision had been made and the silence was not acknowledged.

The recovery followed the student's prediction. At 16:02:45 the proposal was rebuilt from R5's own answer for 8546367002 (P-PLANTED-2026-12-11-2), and the lookup check, rerun on that evidence, passed. The student approved the rebuilt proposal (D-PLANTED-2026-12-11-2, decided at 2026-12-11T21:24:17Z), and the gate published it under `failure/planted/approved/`, citing the matching answer.

## What this run does not show

- That any posting suits a real person: the persona, Alex Morgan, is fictional.
- Whether the 253 deferred postings are open or closed.
- Why a posting answered 404: the board no longer serves it at that address, which is not the same as the job being filled.
- That the sponsorship readings are right: under APPROVAL.md the student reviews the full wording of each hedged passage.
- Anything about other boards: the run covers Anthropic and Databricks on Greenhouse and Linear on Ashby.
