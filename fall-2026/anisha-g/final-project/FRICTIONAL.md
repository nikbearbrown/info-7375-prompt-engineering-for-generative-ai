# FRICTIONAL — Final Project
*My honest log, reviewed by me (Anisha) after the work
## December 21, 2026 — Sitting 1: Setup and live run

I started the final project by reusing the work from JS5 instead of building everything from scratch (commit 51362c3).

I prepared my premortem, failure cases and failure prediction before the controlled failure run (commit 3ae1d65). The failure cases are tested in `tests/test_failure_cases.py`.

During the fresh project copy run, Claude Code encountered errors because the logs directory and a required memory version were missing (commit 0d67782).

This showed me that a project working in an existing folder does not necessarily mean it will work in a fresh copy. I accepted that reproducibility was still a weakness and needed to be documented.

## December 21, 2026 — Sitting 2: Held-out evaluation

I reviewed 12 held-out postings using the fictional persona Nadia's requirements.  I prepared 11 must-skip labels and one keep label before the agent's decisions were revealed. The labels were frozen before the evaluation run (commit 9af12e4).

The agent agreed with 10 of the 12 labels, but its only held-out keep was a posting marked as must-skip (commit 72bc06b).

Initially, the agreement and skip rates looked encouraging. However, the keep precision showed a different picture. Across both evaluation sets, only one of the four jobs kept by the agent matched the evaluation labels.

I learned that a high agreement rate does not necessarily mean the agent is making useful recommendations.

## December 21, 2026 — Sitting 3: Human approval and gate refusal

I initially approved a four-job shortlist, but the gate refused it because three postings were on the must-skip list (commit 72bc06b).

Instead of trying to override the gate, I accepted its refusal and narrowed my approval to the Stripe Data Analyst Intern position. The gate returned APPROVE at 06:27:34 IST (commit afe9d3b).

This showed me that human approval should not automatically override safety rules. The gate needs to protect the workflow even when my initial decision is unsuitable.

## December 21, 2026 — Sitting 4: Independent review

Before the independent review, I expected weaknesses involving keyword-based filtering, the small evaluation sample, identity verification and data protection (commit 0bb613d).

The independent review was conducted using the prompt saved in `review/prompt.txt`. The reviewer identified ten concerns (commit e42e8aa).

The two most important issues were that approval was recorded before the human saw the proposal and that fresh approval after recovery was not actually enforced by the gate.

I accepted all ten findings as genuine concerns based on the supplied evidence, while recognizing that some technical details still required verification (commit fcbaa11).

I chose to prioritize findings #1 and #2 because they directly affected human control and failure recovery. I asked Claude Code to implement the fixes using a test-first approach.

I did not want to describe the remaining limitations as fixed when they had not been resolved.

## December 21, 2026 — Sitting 5: Testing the approval and recovery fixes

Claude Code created the regression tests in `tests/test_review_fixes.py` before implementing the fixes. The recorded results show that all seven tests failed against the earlier implementation (commit f590fd3).

After Claude Code implemented the fixes, all seven regression tests passed (commit fd2cea5).

This provided evidence that the tests could distinguish the earlier incorrect behavior from the corrected behavior.

I personally ran four commands in Terminal to repeat the approval, failure and recovery sequence (commit 899826f).

First, I reviewed the displayed Stripe proposal and entered APPROVE 669ce43c. The gate returned APPROVE at 06:43:08 IST.

Next, I ran the controlled failure. A closed Lyft posting with an HTTP 404 record was added to a constructed shortlist. The stale report incorrectly claimed that both jobs were live.

The checker detected one contradiction, the gate returned REFUSE, and my approval was revoked at 06:43:17 IST.

I then ran the recovery command. The closed posting was removed, and the corrected report returned one supported claim and zero contradictions.

The important result was that the recovered fingerprint matched the original fingerprint, but the gate still refused the revoked approval at 06:43:59 IST.

Finally, I ran the approval command again, reviewed the displayed proposal and entered the fingerprint confirmation. The posting returned HTTP 200, and my fresh approval at 06:44:47 IST returned APPROVE.

I accepted this recovery because the gate actually enforced the requirement for fresh approval instead of simply printing a warning.

The final observed sequence was APPROVE, REFUSE, REFUSE and APPROVE (commit 899826f).

I understood that a matching fingerprint alone is not enough to make an approval valid. Once an approval is revoked after a failure, it must remain invalid even if the original proposal is restored. Otherwise, the recovery process could bypass human oversight.

Claude Code implemented the technical changes and regression tests. My role was to review the proposal, provide the confirmations, run the four recovery commands and examine the results.

## December 21, 2026 — Sitting 6: Final reflection and decision

My final decision is NARROW. I recorded this decision and the remaining limitations in the project documentation (commit 95aabb8).

The agent is useful for collecting, filtering and organizing public job postings, but the evaluation and independent review showed that it is not reliable enough to make decisions without human supervision.

The controlled recovery demonstrated an improvement, but it did not resolve every weakness. Identity verification, permission enforcement, evaluation quality, reproducibility and the actual production report writer still have limitations.

I recorded my review of the recovery in Section 6 of `FAILURE_PREDICTION.md`, comparing the observed results with my planned recovery (commit 1e00750).

I learned that I should not judge an agent only by whether its commands run successfully or its tests pass. I need to understand what the evidence demonstrates, what it does not demonstrate and whether the remaining risks are acceptable.

In future projects, I will write predictions before running tests, examine failures instead of hiding them, and keep important decisions under human control.
## December 21, 2026 — Sitting 7: The demo recording

I prepared and recorded my project demonstration, explaining the agent's workflow, permissions, approval gate, controlled failure, recovery and evaluation limitations. Because I had a cough, I used the macOS Samantha synthetic voice to narrate my script.

I recorded two takes, with the first take documented in commit 0838a74 and the second in commit 1a786db. Preparing the demonstration helped me explain why a matching fingerprint cannot restore a revoked approval and why my final decision remains NARROW.
## What I accepted, modified or rejected from Claude

I accepted Claude's audit findings and the two priority fixes after checking the recovery results.

I modified the original four-job shortlist by keeping only the Stripe Data Analyst Intern position. I also changed my interpretation of the evaluation results because high agreement did not mean the agent was recommending suitable jobs.

I rejected the earlier recovery behavior that allowed an old approval to be reused after a failure. I insisted that the gate enforce fresh approval rather than simply display a warning.

I also rejected treating the successful controlled failure test as proof that the entire agent was reliable. I kept the unresolved limitations in my documentation and chose NARROW instead of giving unrestricted approval.

## AI assistance disclosure

Claude Code assisted with implementation, test creation, project documentation, technical review and Git commits.

I personally entered the approval confirmations and ran the four commands in the final recovery sequence. I distinguish these observed results from technical claims supplied by the AI tools that I have not independently verified.

The commit hashes identify the recorded project versions supporting the work described in each sitting.

This log was assembled retrospectively from the available evidence rather than written immediately after every sitting.

Final decision: NARROW
Name: Anisha Gaikar
Date: December 21, 2026