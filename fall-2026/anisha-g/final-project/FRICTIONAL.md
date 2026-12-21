
# FRICTIONAL — Final Project
*My honest log, reviewed by me (Anisha) after the work,  These entries are retrospective and based on the December 21 run and review evidence.*

## December 21, 2026 — Sitting 1: Setup and live run

I started the final project by reusing the work from JS5 instead of building everything from scratch. The fresh project copy encountered errors because the logs directory and a required memory version were missing.

This showed me that a project working in an existing folder does not necessarily mean it will work in a fresh copy. I accepted that reproducibility was still a weakness and needed to be documented.

## December 21, 2026 — Sitting 2: Held-out evaluation

I reviewed 12 held-out postings using the fictional persona Nadia's requirements.  I prepared 11 must-skip labels and one keep label before the agent's decisions were revealed.

The agent agreed with 10 of the 12 labels, but its only held-out keep was a posting marked as must-skip.

Initially, the agreement and skip rates looked encouraging. However, the keep precision showed a different picture. Across both evaluation sets, only one of the four jobs kept by the agent matched the evaluation labels.

I learned that a high agreement rate does not necessarily mean the agent is making useful recommendations.

## December 21, 2026 — Sitting 3: Human approval and gate refusal

I initially approved a four-job shortlist, but the gate refused it because three postings were on the must-skip list.

Instead of trying to override the gate, I accepted its refusal and narrowed my approval to the Stripe Data Analyst Intern position. The gate returned APPROVE at 06:27:34" IST.

This showed me that human approval should not automatically override safety rules. The gate needs to protect the workflow even when my initial decision is unsuitable.

## December 21, 2026 — Sitting 4: Independent review

Before the independent review, I expected weaknesses involving keyword-based filtering, the small evaluation sample, identity verification and data protection.

The reviewer identified ten concerns. The two most important issues were that approval was recorded before the human saw the proposal and that fresh approval after recovery was not actually enforced by the gate.

I accepted all ten findings as genuine concerns based on the supplied evidence, while recognizing that some technical details still required verification.

I chose to prioritize findings #1 and #2 because they directly affected human control and failure recovery. I asked Claude Code to implement the fixes using a test-first approach.

I did not want to describe the remaining limitations as fixed when they had not been resolved.

## December 21, 2026 — Sitting 5: Testing the approval and recovery fixes

I personally ran four commands in Terminal to repeat the approval, failure and recovery sequence.

First, I reviewed the displayed Stripe proposal and entered APPROVE 669ce43c. The gate returned APPROVE at 06:43:08 IST.

Next, I ran the controlled failure. A closed Lyft posting with an HTTP 404 record was added to a constructed shortlist. The stale report incorrectly claimed that both jobs were live.

The checker detected one contradiction, the gate returned REFUSE, and my approval was revoked at 06:43:17 IST.

I then ran the recovery command. The closed posting was removed, and the corrected report returned one supported claim and zero contradictions.

The important result was that the recovered fingerprint matched the original fingerprint, but the gate still refused the revoked approval at 06:43:59 IST.

Finally, I ran the approval command again, reviewed the displayed proposal and entered the fingerprint confirmation. The posting returned HTTP 200, and my fresh approval at 06:44:47 IST returned APPROVE.

I accepted this recovery because the gate actually enforced the requirement for fresh approval instead of simply printing a warning.

Claude Code implemented the technical changes. My role was to review the proposal, provide the confirmations, run the commands and examine the results.

## December 21, 2026 — Sitting 6: Final reflection and decision

My final decision is NARROW.

The agent is useful for collecting, filtering and organizing public job postings, but the evaluation and independent review showed that it is not reliable enough to make decisions without human supervision.

The controlled recovery demonstrated an improvement, but it did not resolve every weakness. Identity verification, permission enforcement, evaluation quality, reproducibility and the actual production report writer still have limitations.

I learned that I should not judge an agent only by whether its commands run successfully or its tests pass. I need to understand what the evidence demonstrates, what it does not demonstrate and whether the remaining risks are acceptable.

In future projects, I will write predictions before running tests, examine failures instead of hiding them, and keep important decisions under human control.

## AI assistance disclosure

Claude Code assisted with implementation, test creation, project documentation and technical review. 

I personally entered the approval confirmations and ran the four commands in the final recovery sequence. I distinguish these observed results from technical claims supplied by the AI tools that I have not independently verified.

This log was assembled retrospectively from the available evidence rather than written immediately after every sitting.

Final decision: NARROW
Name: Anisha Gaikar
Date: December 21, 2026