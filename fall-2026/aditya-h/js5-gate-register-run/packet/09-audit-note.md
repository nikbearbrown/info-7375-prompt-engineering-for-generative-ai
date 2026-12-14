# 9. Audit note and Gap Account

## Predictions: written before the review (2026-12-13)

Aditya chose these predictions in chat (multiple choice, options drafted by Claude Code) **before** the reviewer saw anything:

1. **Approved an escalated item.** Aditya approved #6 although the agent flagged it `escalate` (sponsorship not stated). The gate allowed it, so a reviewer will say the escalate path has no teeth.
2. **The evaluation set is too easy.** It was 100% skipped, but it may be built from postings the filter rejects anyway (e.g. the no-sponsorship examples have no product title), so it can't really embarrass the proposal.
3. **Repo size and zip links.** `runs/` is large, and packet links into JS1–JS4 break in a zip of the JS5 folder alone.

Not predicted (an option Aditya didn't pick): "a single human approver, no second approver".

## Review: who, and how

- **Reviewer:** an **independent Claude Code subagent**, on 2026-12-13, started right after the predictions were committed (`235a1145`, 19:33 EST), before gate v2 (`b18db0f8`, 19:37).
- **What it could do:** read-only access to this folder, and it could run the offline tests, `claims.py` and `linkcheck.py`.
- **What it couldn't see:** it was told **not** to read this file, so it never saw the predictions.

## Findings and Aditya's judgment

| # | finding (summarized) | Aditya's judgment | what happened |
|---|---|---|---|
| 1 | "escalate" doesn't bind: #6 was approved while escalated | **genuine** (predicted, #1) | gate v2: an escalated item can't be approved |
| 2 | the evaluation set can't embarrass the proposal: rows were selected by the same rules that judge them; nothing from the real shortlist | **genuine** (predicted, #2) | evaluation set v2 adds 5 real conditional-sponsorship postings and marks by-construction rows |
| 3 | the sponsorship "yes" is boilerplate ("We do sponsor visas! However … not for every role") | **genuine** (not predicted) | gate v2: a mixed statement escalates |
| 4 | the controlled failure's check isn't isolated; results were unfilled; dead code; the recovery predated the failure | **genuine** (not predicted) | results filled, dead code removed, failed board → defer, a real recovery after the audit ([results](../CONTROLLED-FAILURE.md) <!--says: The real recovery came after the failure and the audit-->) |
| 5 | C6 and C7 are true by construction | **genuine** (not predicted) | C6 recomputed from the fresh listing; C7 labeled by construction |
| 6 | the approval record can't prove a human gave it; there are no timing checks | **genuine** (not predicted) | timing checks added; **the proof part is in the Gap Account** |
| 7 | scope is checked against a hard-coded list, not `boards.json` | **false positive** in impact. Aditya: *"I considered this a false positive in terms of its functional impact because the hard-coded list still restricts the agent to the intended boards. However, I acknowledge that there is a discrepancy between the documentation and implementation that should be addressed."* | fixed anyway: scope is read from `boards.json` |
| 8 | the 97.6% skip rate comes entirely from the filter | **genuine** (not predicted) | reported in the artifact (C2) |
| 9 | "written before the code" is only minutes apart | **false positive.** Aditya: *"I don't think the short time between commits invalidates the process. I reviewed and approved the requirements before the implementation began. The order of events matters more to me than the time difference between them, although this does not establish that the documents were written independently of AI assistance."* | no change |
| 10 | pause wasn't checked everywhere; link to document 10 missing | **genuine** (predicted in part, #3) | pause is checked in `record` and `controlled_failure`; document 10 written |

**How the predictions did:**
- **Prediction 1 (escalation) and prediction 2 (eval set too easy):** both found.
- **Prediction 3 (repo size / zip links):** only partly found (the missing link).
- **The most serious findings (3, 4, 5, 6) were not predicted.**

## Gap Account: what a reviewer of this kind could never reach

*Drafted by Claude Code from the session record; reviewed by Aditya before sign-off.* A read-only reviewer that sees only the repository, even a careful one, **cannot reach**:
1. **Whether a human actually made the approvals.** `approvals/*.json` says `approver: Aditya Hasija, channel: human-chat`, and code wrote it. The only evidence is the chat transcript, which stays on Aditya's machine under the course privacy rule. The reviewer has to trust the record or ask Aditya.
2. **Whether the decisions were good ones.** Whether "Product Manager, Compute" is worth Maya's time, or whether approving an escalated item was reasonable, depends on a person's goals. A reviewer can check consistency, not judgment.
3. **The world after the review.** Liveness, sponsorship practice and posting text change after the reviewer looks. It can't see that a posting dies tomorrow, or what a recruiter would actually say about an H-1B transfer.
4. **What the employers actually do about sponsorship.** "We do sponsor visas! However…" can only be settled by asking a recruiter or an immigration advisor. The agent and the reviewer both read the same text.
5. **Consent and terms that live outside the repo.** Whether recruiters named in postings would object, and each site's terms of use (REGISTER: not checked in detail).
6. **Whether the author understands the work.** A TA asking Aditya to explain a verdict reaches this; a file review doesn't.
7. **Its own blind spots.** The reviewer is another Claude model reading Claude-written code and prose. Mistakes in how both model the task (e.g. that a sponsorship "yes" is boilerplate) were only found here because the reviewer happened to read the posting text. A human recruiter would know it at once.
