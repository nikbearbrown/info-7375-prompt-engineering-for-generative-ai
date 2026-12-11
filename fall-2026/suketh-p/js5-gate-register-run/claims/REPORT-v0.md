# Report: Job-Search Agent 5, the supervised run of 2026-12-11

Version 0. Claude Code drafted it from the saved records on 2026-12-11, and it is frozen in its own commit. The claim-to-evidence graph (`claims/graph.json`, checked by `checks/claim_graph.py`) is built from this version afterwards. Times are EST unless a record's own UTC time is quoted.

## What ran

The student approved every request below in writing beforehand, for its run ID and its request cap (`approvals/APPROVALS.md`).

- R3, `2026-12-11-live-1`, 09:42:38 to 09:42:40: three board requests, each answered HTTP 200. Anthropic listed 707 postings, Databricks 809 and Linear 31: 1,547 in all. The run ended "incomplete" on purpose: no approval was given to save the memory, so the memory file was not written.
- R4, `2026-12-11-lookups-1`, 09:43:15 to 09:43:46: 32 lookups, each at one posting's own address. The 2 controls, postings the capture still listed, answered 200 and named themselves. The 30 postings that the memory remembered and the capture no longer listed each answered 404.
- R5, `2026-12-11-shortlist-1`, 11:27:38 to 11:27:46: the 8 postings of the queue's first batch, each looked up at its own address. All 8 answered 200 and named the planned posting.
- R1 and R2, approved for 2026-12-10, did not run: the student's failure prediction had not arrived, and no request was to run before it.

## What the agent decided

The challenge set is 12 postings that the student labelled keep or skip before any verdict was computed on them. The agent skipped 8 of the 12 (66.7%) and escalated the other 4 to the student. It kept no posting the student labelled skip, and skipped none the student labelled keep.

The filter alone, the screen carried over from JS4 (v0.2), kept 5 of the 12, and the student had labelled 3 of those 5 skip. The checks added in JS5 skipped one of the three (E01: the posting requires U.S. citizenship or a clearance) and escalated the other two on hedged sponsorship wording.

Over the whole run the agent held 1,830 postings: the 1,547 the capture listed, and 283 that the memory listed at its latest capture of their board and that today's capture no longer lists. It skipped 1,547 (84.5%), escalated 29, deferred 253 and kept 1. The 253 deferred postings are remembered ones that were not looked up, so nothing is known about them today.

## The gate

The 30 postings the agent did not skip form the queue, in the filter's rank order, in batches of 8 (`proposals/queue-2026-12-11-live-1.json`).

- Proposal P-2026-12-11-1 put the first batch of 8 to the gate. Seven of the 8 carry hedged sponsorship wording, which the gate always escalates. The gate's check at 11:30:56 escalated it. The student approved it (D-2026-12-11-1, 11:37:02), and the gate escalated it again: an approval cannot override hedged wording. Nothing was published.
- Proposal P-2026-12-11-2 put the batch's eighth posting to the gate alone: Databricks 8546367002, AI Engineer – Forward Deployed Engineering (AI FDE), in the United States, paying $182,000 — $250,208 USD, and silent about sponsorship. The student approved it and acknowledged the silence (D-2026-12-11-2, 11:37:09). The gate approved it and published `approved/P-2026-12-11-2.md`, once.
- A second decision under the ID D-2026-12-11-2 was refused: a decision ID is single-use.

The one approved posting was live when it was approved: it answered 200 at its own address at 11:27:45, 9 minutes before the decision and inside the 6-hour limit.

## The controlled failure

Before any live request, the student predicted (`failure/PREDICTION.md`, committed at 09:42:07) that a lookup could record a posting as open on a valid answer for a different posting, and that comparing the planned ID with the ID inside the saved answer would catch it.

At 11:44:15 the failure was triggered on purpose, in a labelled copy of R5 (`failure/planted/`). The saved answer for Databricks 8546367002 was replaced by R4's answer for Databricks 8324875002, the trace was given that answer's SHA-256, and the record still said open. The lookup check (`checks/lookup_check.py`, which imports nothing from the agent) flagged the record, named both postings, and failed with exit 1. The same check passes R4 (32 records) and R5 (8). The gate did not catch the planted record: it deferred that proposal only because no decision had been made and the silence was not acknowledged.

The recovery is the student's: a check by hand of the planted run, then a rebuild with matching evidence, the check rerun, and a fresh decision.

## What this run does not show

- That any posting suits a real person: the persona, Alex Morgan, is fictional.
- Whether the 253 deferred postings are open or closed.
- Why a posting answered 404: the board no longer serves it at that address, which is not the same as the job being filled.
- That the sponsorship readings are right: the student reads the hedged passages by hand.
- Anything about other boards: the run covers Anthropic and Databricks on Greenhouse and Linear on Ashby.
