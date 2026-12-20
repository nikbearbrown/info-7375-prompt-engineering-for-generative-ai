# Audit note — Job-Search Agent 5

*Packet document 9 of 10 (Chapter 15). Structure prepared by Claude Code on 2026-12-13. **The review ran once, on 2026-12-13 from 17:23 to 17:30 ET**, after my predictions were committed (`61627881`). Who wrote what:*
- *My predictions are below, unchanged.*
- *My verdicts are the ones I gave on 2026-12-13. Claude Code wrote them into the table with the evidence from [REVIEW-CHECK](../review/REVIEW-CHECK.md).*
- *The Gap Account was drafted by Claude Code; I reviewed and adopted it on 2026-12-13.*

## How the independent review was conducted

The order (plan G12; [gates.md](gates.md), R1):
1. **My predictions,** written in the section below and **committed before the review runs**.
2. **One fresh Claude session** reviews the packet. It has no memory of the session that built this work.
3. **Its response is committed verbatim** in `review/`, with the date, the model and the cost. The raw session log stays in `review/local-only/`, which git ignores ([REGISTER.md](../REGISTER.md)).
4. **My verdict on each finding:** genuine or false positive, each checked against a file, a test or a record.
5. **My Gap Account.**

**What the reviewer is given:** this packet, [APPROVAL.md](../APPROVAL.md), [REGISTER.md](../REGISTER.md), the code and tests, [the claim-to-evidence graph](../claims/CLAIM-GRAPH.md) and the evidence folders it cites. **Not given:** a real résumé or any personal data (there is none in this project), and the transcripts of the sessions that built it.

**As it ran (2026-12-13).**
- **Four files withheld,** so the reviewer could not see my predictions or anything restating them: this file, `FRICTIONAL.md`, `checks/eval-score-2026-12-13/summary.md` and `review/run_review.py`. The prompt is neutral and names none of the areas I predicted.
- **The method,** the prompt and the runner were approved by me and committed (`3c7725f8`) before the review ran.

## My predictions

> **This section is mine**, written on 2026-12-13 and committed before the review runs. Claude Code inserted it from my message, without changes. My preliminary expectations from 2026-12-10 are in [FRICTIONAL.md](../FRICTIONAL.md) ("6. The independent review"). They are not these predictions.

### My Audit Predictions, Before the Independent Review

**Date:** December 13, 2026

I predict that the fresh Claude reviewer will identify at least two substantive weaknesses.

1. **Evaluation independence:** The 53-case evaluation reports 100% agreement, but most labels were not created blindly. I expect the reviewer to question whether this demonstrates accuracy or only consistency with the existing rules.

2. **Eligibility and relevance:** The system can propose postings for review without confirming the fictional candidate's qualifications or work authorization. I expect the reviewer to identify situations where title and keyword matching allow unsuitable postings to reach the review queue.

3. **Evidence limitations:** The controlled failure uses synthetic network responses and code developed with Claude's assistance. I expect the reviewer to question whether these tests independently establish behavior under real-world failures.

4. **Human accountability:** The approval record binds decisions to a name and fingerprint, but it does not authenticate who entered them. I expect this to appear as an unresolved governance limitation.

I predict at least two of these concerns will be supported by the actual evidence. I will assess every finding individually instead of accepting the reviewer's conclusions automatically.

These predictions are being recorded before the independent review. No review findings have been observed yet.

## The review

| | |
|---|---|
| When | 2026-12-13, 22:23:54Z to 22:30:10Z (17:23–17:30 ET), once; not retried |
| Reviewer | One fresh Claude Code session (CLI 2.1.346), model **`claude-opus-5-5`** as the session reported it. Billing also lists `claude-haiku-5-5`, the CLI's own internal use: every tool call was Read, Grep or Glob |
| Method | A read-only copy of 592 committed files, outside the repository. Tools: Read, Grep, Glob only. Also `--safe-mode`, no MCP servers, no saved session, an explicit model, and a $10 cap |
| Result | `success`, 57 turns, 6 min 13 s, **$3.26**; 49 files read or searched |
| Independence (from its own log) | Tools were exactly Read, Grep and Glob; no MCP servers; the working directory was the copy; every path read was inside it; 0 tool errors; no memory folder before or after. Its start-up record has no memory field, so "no memory loaded" rests on the absent memory folder, `--safe-mode`, and the absence of any user-level `CLAUDE.md` |
| Prompt | [`review/independent-review-prompt.md`](../review/independent-review-prompt.md), sha256 `6e0ee267…` |
| Response, verbatim | [`review/independent-review-2026-12-13.response.md`](../review/independent-review-2026-12-13.response.md), sha256 `0cd1451e…`, byte-identical to the session log's final text |
| Metadata | [`review/independent-review-2026-12-13.meta.json`](../review/independent-review-2026-12-13.meta.json). The raw log stays in `review/local-only/`, which git ignores |
| Factual check of each finding | [`review/REVIEW-CHECK.md`](../review/REVIEW-CHECK.md), with read-only probes ([`review_check_probes.py`](../review/review_check_probes.py), [output](../review/review-check-probes.txt)) |

## My verdict on each finding

*My verdicts, as I gave them on 2026-12-13. The evidence column summarizes [REVIEW-CHECK](../review/REVIEW-CHECK.md). The last column maps each finding to my four predictions above (P1–P4).*

| Finding (severity) | My verdict | My evidence | Did I predict it? |
|---|---|---|---|
| F1 Decision, reflection, sign-off missing (high) | **Genuine:** incomplete deliverable | When the review ran, neither file existed; plan G13 scheduled them after the review. Now written ([transfer-reflection](transfer-reflection.md)) and signed ([SIGNOFF](../SIGNOFF.md): SIGNED — NARROW, 2026-12-13) | No |
| F2 The evaluation can't embarrass the proposal (high) | **Genuine:** evaluation-design limitation, including the authorization-pattern gaps | H19–H28 agree as `propose`, yet I approved only 2 of those 10 (C23). Probe 1: four phrasings match nothing (C40). One sub-claim is wrong: L06 is a LIVE authorization case | **Yes:** P1 (evaluation independence) and P2 (title and keyword matching letting unsuitable postings reach review) |
| F3 Dead-case skips aren't the agent's (medium) | **Genuine:** measurement limitation | `evaluation_set.py:221–224` decides dead cases from the case's own liveness field; the agent never sees them (`proposal.py:206–207`). Reworded (C20). The live run skipped 97.2% (C39) | Partly: P1 |
| F4 The shortlist ignores "stops counting" (medium) | **Genuine:** code defect affecting the local shortlist's correctness | Probe 2 on the real code: a later refusal keeps the item; a removed posting stays; a revocation takes effect only at the next apply; no supersession (C41). **Unresolved**; disclosed in APPROVAL §8 and the sign-off | No |
| F5 The deferral case contradicts the code (medium) | **Genuine:** documentation contradiction | REGISTER's case (H13–H15) is skipped, not escalated. Corrected by dated entries in APPROVAL §8 and REGISTER, which now cite L06 | No |
| F6 Approval independence unrecorded (medium) | **Partly genuine:** an accountability evidence gap; the reviewer over-read the transcript requirement | 20 min 20 s from proposal to approval; the approval holds no reasons; the batch-1 Claude review is not saved. The brief's rule covers responses that are *shown*, and transcripts stay local | Partly: P4 is about identity; F6 is about independent judgment |
| F7 The "independent" checker is the same code (medium) | **Genuine:** checker-independence limitation | Identical `json.dumps` line; scenario-specific checks. Probe 3 reproduces both fingerprints without `json.dumps`. "Shares no code" corrected in evidence.md and C29, with a dated addendum to the pre-mortem | Partly: P3 |
| F8 P7 keeps no raw evidence (medium) | **Genuine:** P7 evidence gap and an incorrect citation | `gate.py:156–170` keeps only the posting IDs. The action-surface map's line 35 is corrected by a dated note | Partly: P3 |
| F9 Recovery leaves an unchanged item refused (low) | **Correct observation, but intentional** recovery behavior | My fresh decision covered only the changed item, which meets my recovery standard (`pre-mortem.md:88`) | No |
| F10 Resume without a record (low) | **Genuine:** pause/resume enforcement weakness | `pause.py:42–57` never reads the log. REGISTER, gates and the action-surface map now carry dated corrections | No |
| F11 Orphan planted on purpose (low) | **Correct observation, but intentional:** the orphan demonstration required by the assignment | [orphan-removed.md](../claims/orphan-removed.md) says it was included on purpose | No |
| F12 Test and wrong-version gaps (low) | **Partly genuine:** specifically, missing planted wrong versions for some cases | No wrong version for P3, a 404 treated as live, the budget or escalation-then-approve. Tests exist for the 404, the budget and escalation | No |
| F13 Contest route incomplete (low) | **Genuine, and already disclosed:** incomplete contestability | REGISTER lines 17, 74 and 78: INCOMPLETE and UNRESOLVED, by my decision of 2026-12-12 | No |
| F14 Personal-data scan has no record (low) | **Genuine:** missing scan evidence | No saved record of the JS4 Day 2 scan. A new scan of the 1,622 JS5 postings found 0 email addresses and 0 phone-like numbers (C43) | No |

**My predictions against the findings:**
- **P1 (evaluation independence): supported** (F2, F3).
- **P2 (eligibility and relevance): supported** (F2's title-driven top-of-queue and authorization points).
- **P3 (evidence limitations): partly supported.** F7 and F8 question how independent the evidence is. The reviewer accepted the synthetic controlled failure as meeting the brief and did not raise the synthetic network as a finding.
- **P4 (authenticating the approver): not raised as a finding.** It appears only under the reviewer's "could not check" (who ran `approve.py`). F6 is related but different.
- **My headline prediction:** "at least two of these concerns will be supported by the actual evidence". **Two were supported and one partly.**
- **What I did not predict:** the largest code defect (F4), the documentation contradictions (F5, F8, F10) and the missing deliverables (F1).

## Gap Account: what a reviewer of this kind could never reach

*Drafted by Claude Code on 2026-12-13 from my review decisions and the recorded evidence, for my personal review and adoption.*

The reviewer was a fresh session of the same model that built this work, reading a copy I prepared, with no way to run anything, for six minutes. Whatever lies outside that, it could not reach, however careful it was.

1. **The same kind of mind as the builder.**
   - The reviewer was `claude-opus-5-5`, the model that wrote the code and drafted these documents. A mistake that comes from how that model reads a specification looks right to it in both roles.
   - It found the identical canonical-form line (F7) by comparing text. Only a different derivation (probe 3) could test whether that line was right.
2. **Only what I handed it.**
   - It saw committed files only, with four withheld. It cannot tell whether the records are complete or were selected.
   - It never saw the build sessions: where Claude proposed something and I accepted, changed or rejected it.
3. **No execution and no history.**
   - Every "pass" it accepted rests on output files written by the same toolchain.
   - It could not re-run a test, see git's commit order, or check that a saved response was not edited after it was fetched. The hashes were recorded by the same code.
4. **No contact with the world.** It cannot know whether the two shortlisted postings are still open, or whether the boards return what the saved files show.
5. **No access to me.**
   - It cannot tell whether the labels, approvals and reasons are mine (C35).
   - It cannot tell whether I read the ten postings or skimmed them. That is the attention budget's real test.
   - It cannot tell whether I decided independently of Claude's recommendation (F6).
6. **No legal or personal judgment.**
   - Whether Priya could lawfully take a role with export-control wording (L06) needs an international-student advisor or an immigration attorney.
   - Whether a role fits her needs someone who knows her.
   - A reviewer of this kind can check the rule, not the answer.
7. **No time.**
   - One pass of 57 turns read or searched 49 of 592 files.
   - It cannot see the next weeks: a shortlist going stale (F4), my attention wearing down at review, a second proposal arriving (F4-D).
8. **This check is not independent either.** [REVIEW-CHECK](../review/REVIEW-CHECK.md), which verified the reviewer's premises, was written by the same author as the code.

The rest of the packet:
- [brief](brief.md) · [data-boundary](data-boundary.md) · [action-surface map](action-surface-map.md) · [plan](plan.md) · [gates](gates.md) · [pre-mortem](pre-mortem.md) · [evidence](evidence.md) · [artifact](artifact.md) · **audit-note** · [transfer-reflection](transfer-reflection.md).
