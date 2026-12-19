# My predictions of what the reviewer will find, written before the review

Varnika M · 2026-12-13 · committed **before** the Claude review runs (git shows the order).

*Written by me, in my own words. Claude Code only made this template.* Chapter 15's advice: aim at least one prediction at
a **seam**, a problem between two files that each look fine alone (for example, REGISTER.md says one thing and the code
does another).

**Prediction 1:**

The reviewer may find that the agent does not always identify jobs that require U.S. work authorization or security clearance. This matters because the fictional candidate's authorization status is unknown, so the agent should not assume they qualify.

**Prediction 2:**

The reviewer may question whether the 34 jobs waiting in the queue are handled safely. I want to make sure the agent does not treat queued jobs as approved jobs.

**Prediction 3 (names two files that disagree):**

The reviewer may find a difference between APPROVAL.md and README.md. The approval rules should match the commands and behavior described in the README, especially the re-check and the requirement that approval is tied to the exact proposal.