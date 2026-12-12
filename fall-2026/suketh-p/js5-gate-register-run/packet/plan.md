# Plan · Job-Search Agent 5

*Claude Code drafted this index on 2026-12-11, after the run: it was first committed at 17:07:36 EST (`450749ec`), and Chapter 15 asks for it before Claude executes anything. JS4's plan is the base; JS5's runs followed the student's approvals.*

## The base: JS4's plan

[JS4's PLAN.md](https://github.com/sukethrp/info-7375-prompt-engineering-for-generative-ai/blob/75a49e4abf6ee1857030f7c8749eea98b12ce3b9/fall-2026/suketh-p/js4-plan-evidence-memory/PLAN.md) set the loop's exits, its budgets and the student's review budget of eight postings. JS5 keeps that review budget: "I’ll review up to **eight postings per batch**, carrying forward my JS4 limit" ([APPROVAL.md](../APPROVAL.md#when-my-approval-counts)).

## The runs the student approved

| Request | Run ID | Cap | What happened |
|---|---|---|---|
| R1 and R2 | `2026-12-10-live-1`, `2026-12-10-lookups-1` | 3 and 32 requests | did not run: the student's failure prediction had not arrived by midnight |
| R3 | `2026-12-11-live-1` | 3 requests | ran 09:42:38 to 09:42:40 EST |
| R4 | `2026-12-11-lookups-1` | 32 requests | ran 09:43:15 to 09:43:46 EST |
| R5 | `2026-12-11-shortlist-1` | 10 requests | ran from 11:27:38 EST: 8 requests |
| R6 | `2026-12-11-recheck-1` | 10 requests, at least 3 hours after the gate decision | ran 16:06:44 to 16:06:51 EST: 8 requests |

The requests and the student's replies, word for word: [approvals/APPROVALS.md](../approvals/APPROVALS.md).

## The steps, in the order they ran

Times are EST on 2026-12-11, from each log's own date line, a commit's time where the row names a commit and no log, or UTC as a decision record holds it.

| Time | Step | Record |
|---|---|---|
| 09:15:28 | the student's APPROVAL.md and REGISTER.md, committed as pasted, before any gate code | commits `1159d142`, `bae0670e` |
| 09:27:17 | the student's own gate test, seen failing before any gate code; committed at 09:27:25 | [the RED log](../evidence/test-runs/2026-12-11-gate-student-RED.txt); `tests/test_gate_student.py`, commit `1a0e3f5f` |
| 09:42:07 | the student's failure prediction, committed before any live request | [failure/PREDICTION.md](../failure/PREDICTION.md) |
| 09:42:38 | R3: the three boards | [R3's log](../evidence/live/2026-12-11-R3-live-1.txt) |
| 09:42:55, 09:43:15 | R4's plan, offline; then R4 | [R4's log](../evidence/live/2026-12-11-R4-lookups-1.txt) |
| 09:57:26 | the eval candidates, picked by a script that shares no code with the filter | [the selection log](../evidence/eval/2026-12-11-select-candidates.txt) |
| 10:52:30 | the student's 12 labels, committed before this run's verdicts; JS3's audit already held v0.1 verdicts on 10 of them | commit `cc489cd7` |
| 10:56:08 | the student's filter v0.2 screens R3's capture, offline | [the screening log](../evidence/filter/2026-12-11-screen-live-1-v0.2.txt) |
| 11:17:20 | the labels set beside the agent's verdicts | [eval/RESULTS.md](../eval/RESULTS.md) |
| 11:27:29, 11:27:38 | R5's plan from batch 1 of the queue; then R5 | [R5's log](../evidence/live/2026-12-11-R5-shortlist-1.txt) |
| 11:27:52, 11:30:56 | proposal P-2026-12-11-1; the gate's check on it: ESCALATED | [the check](../evidence/live/2026-12-11-proposal-1-gate-check.txt) |
| 11:36:22 | proposal P-2026-12-11-2 | [the proposal's log](../evidence/live/2026-12-11-proposal-2.txt) |
| 2026-12-11T16:37:02Z, T16:37:09Z | the student's decisions D-2026-12-11-1 and D-2026-12-11-2 | [as pasted](../evidence/live/2026-12-11-decisions-as-pasted.txt) |
| 11:43:35 | the lookup check on R4 and R5: PASS | [the check](../evidence/live/2026-12-11-lookup-check-R4-R5.txt) |
| 11:44:15 | the failure, triggered on a labelled copy of R5; the lookup check fails it | [the trigger log](../evidence/failure/2026-12-11-trigger.txt) |
| 13:34:40 | REPORT.md v0, frozen before its claims were traced | commit `e5d13aaa` |
| 16:02:45 | the proposal rebuilt from matching evidence; the lookup check rerun: PASS | [the rebuild log](../evidence/failure/2026-12-11-rebuild.txt) |
| 16:06:37 to 16:08:06 | R6's plan, R6, and the lookup check on R6: PASS | [R6's log](../evidence/live/2026-12-11-R6-recheck-1.txt) |
| 16:13:58 | the recheck receipts: every posting unchanged | [the receipts' log](../evidence/live/2026-12-11-R6-recheck-receipts.txt) |
| 16:22:49 | REPORT.md v0's claims checked: 37 of 45 supported | [the check](../evidence/claims/2026-12-11-graph-v0-check.txt) |
| 2026-12-11T21:24:17Z | the student approves the rebuilt proposal | [as pasted](../evidence/failure/2026-12-11-recovery-decision-as-pasted.txt) |
| 16:31:24 | REPORT.md v1's claims checked: 51 of 51 supported | [the check](../evidence/claims/2026-12-11-graph-v1-check.txt) |
| 16:40:46, 16:42:03 | PAUSE: REGISTER.md says it pauses collection and publication, and only the gate read it. Two tests failed first; then the fix, and all 649 tests pass | [RED](../evidence/test-runs/2026-12-11-pause-RED.txt), [GREEN](../evidence/test-runs/2026-12-11-pause-GREEN.txt) |
| 16:59:54 | every saved answer scanned for email addresses and phone numbers: one company address, no phone number | [the scan](../evidence/boundary/2026-12-11-contact-details-scan.txt) |
| 17:05:16 | v1's check at 50 of 51: the PAUSE rows had changed a file that one record pinned. The record moved; 51 of 51 again | [the recheck](../evidence/claims/2026-12-11-graph-recheck.txt) |
| 17:07:36 | Claude Code's drafts of the brief, the data boundary, the action-surface map, this plan, the gates and the pre-mortem, after the run; Chapter 15 asks for them before it. Before the run, the student's APPROVAL.md and REGISTER.md, the approvals and the prediction set the gate | commit `450749ec` |
| 17:20:13 | the student's recovery review, committed as pasted | [failure/RECOVERY.md](../failure/RECOVERY.md), commit `a40fa584` |
| 17:20:45 | its 21 statements checked against the records: all match, 3 of them only that a cited file exists | [the check](../evidence/failure/2026-12-11-recovery-facts.txt) |
| 17:28:57 | the student's audit predictions and choice of reviewer, committed before any review | `packet/audit-note.md`, commit `c19b2361` |
| 17:29:23 | the student's revised recovery review: its 17 statements checked against the records, all match, 3 of them only that a cited file exists; then committed with headings | [the check](../evidence/failure/2026-12-11-recovery-facts-revised.txt), commit `9b021024` |
| 17:43:05, 17:43:21 | every file in the folder listed with its SHA-256; the read-only review starts, with only its brief | [the brief](../evidence/packet/2026-12-11-review-brief.txt) |
| 18:07:19 | the student confirms the changed brief | [as typed](../evidence/packet/2026-12-11-brief-confirmation-as-typed.txt) |
| 18:08:52, 18:09:58 | the review's report; every file listed again: all 453 unchanged | [the check](../evidence/packet/2026-12-11-review-integrity.txt) |
| 18:24:06 | the student's transfer reflection with the decision, and Frictional entries 2 to 5 | [as pasted](../evidence/packet/2026-12-11-reflection-frictional-as-pasted.txt) |
| 18:29:50 | their 22 statements of fact checked against the records: all match | [the check](../evidence/packet/2026-12-11-reflection-frictional-facts.txt) |
| 19:11:28 | the student's rulings on the review's 14 findings, the Gap Account and the sign-off | [as pasted](../evidence/packet/2026-12-11-rulings-gap-signoff-as-pasted.txt) |
| 19:13:52 | the student's labels set beside what was on record about the same postings before them: v0.1 verdicts on 10 of the 12 | [the cross-check](../evidence/eval/2026-12-11-labels-vs-earlier-verdicts.txt) |
| 19:13:52 | the Python counted by who wrote it, and checked against PEP 8 | [the count](../evidence/packet/2026-12-11-code-estimate-and-style.txt) |
| 19:14:42 | REPORT.md v2's claims checked: 56 of 56 supported | [the check](../evidence/claims/2026-12-11-graph-v2-check.txt) |

## Dependencies and replanning

- No live request before the student's prediction. It had not arrived by midnight on Dec 10, so R1 and R2 never ran, and R3 and R4 replaced them on Dec 11.
- The eval candidates were picked before the student labelled them, and the labels were committed before this run computed any verdict on them. JS3's v0.1 audit already held verdicts on 10 of the 12, and all 12 labels match the group each was picked for ([the cross-check](../evidence/eval/2026-12-11-labels-vs-earlier-verdicts.txt)).
- R5 looked up batch 1 of the queue; the proposals used R5's answers; R6 waited at least 3 hours after the gate decision.
- A batch holds at most 8 postings, and the rest stay queued: the queue held the 30 postings of the capture that the agent did not skip, in 4 batches of up to 8.
- A posting that changes at the recheck sends a revised proposal back to the student. At R6 none had changed.

## When the plan stops

The gate's outcomes, and the order in which they apply: [gates.md](gates.md). Before the gate, the commands stop on their own:

- Before any request: a PAUSE file; a lookup approval that does not name the run or cover the plan; a planned address outside the lookup rule, or one planned twice ([jobwatch/lookup.py](../jobwatch/lookup.py)).
- During a lookup run: at most one request a second, and the run stops at the first HTTP 429, the board asking it to slow down.
- The board run (R3): JS2's budgets, at most 4 boards, 4 requests and 30 seconds; a run that may not save the memory ends "incomplete".
