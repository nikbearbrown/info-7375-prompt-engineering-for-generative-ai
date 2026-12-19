# Gates (packet document 5/10)

Arundhati K · INFO 7375 · Final Project · persona: fictional (see SOURCES.md)

> Skeleton written by Claude Code on 2026-12-13. The questions are quoted from the assignment brief (Chapter 15 packet
> list) and are **not** a proposed structure. Everything under **[ARUNDHATI]** is mine, in my own words. Later changes go
> under **Revisions** with a date.

**What the brief asks:** the human approvals, each tied to what the approver saw. Also the gate *device*: the contract and tests I wrote **before** Claude implemented.

## [ARUNDHATI]

*My text, pasted verbatim by Claude Code; sent 2026-12-19 15:28 EST. Written before any build of the sponsor integration. Q1–Q3 reuse my own JS5 APPROVAL.md answers (12-11), which Claude Code quoted back to me on request.*

### 1. Who decides, and which decisions are allowed?
Only I can approve or reject a posting. It's my job search and my responsibility to make the final decision. Nobody else should approve on my behalf.
My agent can refuse a posting that explicitly requires an active US security clearance. If a posting has no salary or compensation information, I want it deferred until I review it. Unclear F-1/CPT eligibility or visa sponsorship requirements should be escalated for appropriate review, including contacting Northeastern OGS when needed.

### 2. What must I see for each posting before approving it?
I want to see all the information presented for each posting before making a decision. This includes the job title, employer, location, source URL, job description, eligibility details and sponsor-check result. For a sponsor match, I also want to see the legal entity name and the corresponding dataset line number. Everything shown, including the sponsor result and its evidence, must be included in the approval fingerprint.

### 3. What makes an approval stop counting?
An approval expires after 24 hours because job postings can disappear or change quickly. If a posting's text, employer match, sponsor result, legal entity or supporting dataset line changes, the old approval must no longer count. If the posting disappears or any information covered by the fingerprint changes, I need to review and approve it again.

### 4. What do I do with a `needs a person` employer?
If the sponsor check shows multiple possible legal entities, I will review the candidates myself and verify the correct employer before allowing the posting to move forward. My D3 rule is `human review`, not `unknown`, because possible matches exist but the agent cannot safely choose one. The posting stays on hold until I review it.

### 5. What must my tests prove?

* A posting that explicitly requires an active US security clearance must be refused.
* A posting without salary or compensation information must be deferred for my review rather than automatically rejected.
* Unclear F-1/CPT eligibility or visa sponsorship requirements must be escalated for appropriate review.
* If the posting text or sponsor result changes after approval, the old approval must become invalid.
* A posting with an ambiguous sponsor match must be marked `needs a person` and must never be treated as a verified match automatically.

## Revisions
