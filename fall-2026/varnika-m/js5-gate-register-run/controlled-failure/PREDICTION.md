# Controlled failure: my prediction, written before the trigger

Varnika M · 2026-12-13 · committed **before** the failure is triggered (git shows the order).

*Written by me, in my own words. Claude Code only made this template with the four headings.*

**1. The failure I expect:**

I expect one of the jobs I approved to be missing from the new fetch. This simulates what would happen if a job closed or disappeared after I approved it. The old approval might still exist, but it should no longer be valid.



**2. The independent check that should catch it, and why it is independent:**

The independent re-check should compare the approved job IDs against the jobs in the new fetch. If an approved job is missing, the check should detect the difference and mark the approval as stale. This is independent because it checks the newly fetched data instead of trusting the original proposal or my earlier approval.

**3. What "caught" will look like (what I expect to see on screen or in a file):**

I expect the re-check to report that the approved posting is missing or that the proposal has changed. The gate should refuse to apply the old approval. I also expect the result to be recorded in the run evidence or gate log.

**4. How I will recover, and what I will review before I say yes again:**

I will not reuse the old approval. I will review the new fetch and the changed proposal, check which posting disappeared, and make a fresh decision. Before approving again, I will verify that the job is still present and that the new approval matches the exact proposal.
