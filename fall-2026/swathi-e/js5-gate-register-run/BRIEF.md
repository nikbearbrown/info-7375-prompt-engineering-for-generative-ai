# JS5 — Project Brief

**Name:** Swathi Baba Eswarappa  
**Date:** December 4, 2026  
**Authorship:** I provided the project context and decisions. ChatGPT helped draft and revise the wording, and Claude Chat reviewed it for gaps. I reviewed and approved the final brief.

## 1. Need

I'm looking for full-time opportunities in data and AI, and reviewing hundreds of postings manually takes a lot of time. I built this agent to help filter postings and identify which ones are worth reviewing. The filter criteria come from the fictional persona Priya Nair, not my real résumé, which is never used in this project.

## 2. Consenting owner

I am the owner of this agent. I decide when it runs and whether to approve a shortlist. The agent cannot approve recommendations on my behalf.

## 3. Affected people

I am affected by the recommendations because they influence what I choose to review. Employers and recruiters could also be affected if their postings are classified incorrectly or their information is handled improperly.

## 4. Success condition

I want the agent to skip at least 50% of evaluated postings while reporting uncertain results separately. Success also means all gate tests pass, the controlled-failure posting is refused, and every claim in my final report can be traced to evidence in CLAIM-EVIDENCE.md. Any unsupported claim must be removed or clearly labelled.

## 5. Non-purpose

This agent is not meant to apply for jobs, send emails or messages, log into accounts, or make employment or immigration decisions for me.

## 6. Decision scope

The agent can evaluate postings, assign scores, classify them and recommend which ones need review. It can also refuse, defer or escalate proposals. I remain responsible for approving recommendations, reviewing authorization concerns and deciding whether to act on a job.

## 7. When this workflow is inappropriate

I should not use this workflow when personal data cannot be handled safely or when the available evidence is too incomplete to support a trustworthy result.

When data is outdated, the gate defers. When authorization wording matches my section 5.5 phrases, the gate refuses a restriction-only posting or escalates when both sponsorship-offer and restriction phrases appear. Other wording may not be detected.

I also should never treat historical or simulated results as proof that a posting is currently available.
