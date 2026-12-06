# JS5 — Frictional Log

**Project:** Job-Search Agent 5 — The Gate, the Register, and the Supervised Run  
**Dates covered:** December 2–5, 2026

These are the moments when a check, suggestion, or result made me reconsider what I could responsibly claim about my agent. I kept the original evidence rather than rewriting it to make the outcome look better.

## Entry 1 — December 2: Existing privacy problems in earlier Git history

**What I tried:** I asked Claude Code to inspect the data sources and storage locations without changing files or printing people's private information.

**What happened:** The inspection found recruiter names in raw job responses already committed in JS3 and my home-directory path in older committed logs. Deleting a current file would not erase those earlier Git commits.

**What I accepted, changed, or rejected:** I accepted the finding and recorded it in REGISTER.md. I declined the suggestion to contact the TA at this stage. I also rejected the idea that documenting the issue means it has been cleaned up. After the independent review, I approved wording that accurately says no guidance was requested, rather than saying it was still awaited.

**What remains unresolved:** The older committed information remains in Git history; no outside guidance was requested, and I have not verified every possible backup or copy.

**Evidence:** `REGISTER.md` sections 1, 5 and dated corrections; commits `27277f69`, `a7c1d1e1`, `fa1046d8`.

## Entry 2 — December 3: The controlled failure caught what the filter accepted

**What I tried:** I wrote a premortem prediction, then used a SEEDED posting with wording excluding candidates who require employer sponsorship.

**What happened:** The earlier filter shortlisted the posting with score 8, but the JS5 gate returned REFUSE for the restriction. The original filter result was left in place.

**What I accepted, changed, or rejected:** I accepted the gate's refusal and decided to keep R6 unchanged rather than quietly repairing the earlier filter after seeing the outcome. I also kept the limitation visible: there had been an earlier in-memory preflight, and the filter and gate share a text-processing helper.

**What remains unresolved:** This was a synthetic failure, not a comprehensive demonstration that the gate interprets every real employer's sponsorship requirements correctly.

**Evidence:** `PREMORTEM.md`; C5 controlled-failure evidence; commits `f42c6578`, `044593d8`.

## Entry 3 — December 4: Decisions were returned but the audit trail was incomplete

**What I tried:** I ran a C7b demonstration with a simulated approval and scenarios involving changed fields, stale data, and a clock mismatch.

**What happened:** The decisions returned the expected results, but the demonstration's audit file had only one event, from simulated approval. Refusals and deferrals were returned without all being appended to the persistent audit log.

**What I accepted, changed, or rejected:** I accepted the demonstrated decisions but rejected any claim that the audit trail was complete. After the review raised Finding 3, I chose to document the limitation instead of adding another code-change cycle.

**What remains unresolved:** `decide` and `check_use` do not automatically persist every refusal or deferral, and review-session plans are not automatically logged. This does not fully satisfy the event-recording behavior in APPROVAL.md.

**Evidence:** `evidence/runs/c7-gate-demonstration/`; `APPROVAL.md`; independent review Finding 3; commit `72f6000a`.

## Entry 4 — December 4–5: The independent review found a stale-data bypass

**What I tried:** I requested a fresh Claude Code session to review the implementation offline, independently of the development session.

**What happened:** The reviewer showed that altered timestamps, hashes, and posting fields could make old data appear valid. The existing tests had passed because they had not challenged that assumption. We used RED/GREEN evidence to correct the issue.

**What I accepted, changed, or rejected:** I accepted Finding 1 as serious and chose a test-first fix. After C9 GREEN, **Claude Code itself reported that the first correction was incomplete**: a caller could omit the run record and missing board sources were not refused. I chose Option A to finish the fix in C9b, rather than treating C9 as complete.

**Result and remaining limit:** C9b RED had four failing new tests; C9b GREEN passed 144/144. Twenty-seven existing calls were updated only to pass the mandatory run record, with no existing assertion changes. The corrected implementation has **not** had a second independent review.

**Evidence:** `evidence/review/REVIEW-2026-12-04.md`; C9 RED `4269d560` → GREEN `9886fccb`; C9b RED `173c22f0` → GREEN `dc30f6a6`; `README.md`.

## Entry 5 — December 5: I corrected governance wording instead of overstating implementation

**What I tried:** I reviewed the independent findings against REGISTER.md and approved targeted corrections suggested by Claude Chat.

**What happened:** The register said guidance was awaited even though I had not requested it. It called the pause rule untested when `gate.s0_check` had tests, and said the check recorded `paused_by_owner` when it only returned that status. The original corrections introduction then counted three changes instead of four.

**What I accepted, changed, or rejected:** I accepted the four corrections and the follow-up count fix. Each is dated with old wording, new wording, and a reason. I did **not** claim that correcting the text integrated the pause check into the run scripts.

**What remains unresolved:** No committed run script calls `gate.s0_check`, so the pause workflow has not been demonstrated end to end.

**Evidence:** `REGISTER.md` Corrections (Dec 5, 2026); `tests/test_pause.py`; commits `a7c1d1e1`, `fa1046d8`.

## Entry 6 — December 5: My final decision had to reflect what the evidence does not prove

**What I tried:** I compared the audit findings, my original predictions, the controlled run, and the final tests while preparing the Gap Account and transfer reflection.

**What happened:** Several important things remained unverified: the identity behind an approval string, whether historical jobs were currently open, whether very high skip rates had discarded suitable jobs, and whether every decision was permanently logged.

**What I accepted, changed, or rejected:** I rejected a full SHIP decision and chose **NARROW**. The agent can prepare a bounded shortlist from authorized saved data for me to review, but it cannot independently apply or make hiring decisions for me. I also kept document-level contribution disclosures in `SOURCES.md` rather than adding repeated authorship lines to my personal reflection.

**What remains unresolved:** There has been no new JS5 live collection or authenticated real-world approval, and the completed C9b fix has not been independently re-reviewed.

**Evidence:** `AUDIT-NOTE.md` Parts 2–3; `TRANSFER-REFLECTION.md`; `SOURCES.md`; commit `f00d7b30`; `CLAIM-EVIDENCE.md` December 5 update.

## Traceability

My Claude Code prompts are kept locally rather than committed as a complete prompt transcript. Expected values and test-first steps are reflected in the committed rules, tests, run logs, and dated commits. The commit history and linked evidence provide a way to inspect what changed, but they are not a complete record of every conversation.
