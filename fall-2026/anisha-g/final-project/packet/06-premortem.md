# 06 · Premortem
*Written by Anisha, before the final-project build. Committed blank first so git shows when it was filled in.*

## The failure I predict

I expect the agent to report that all shortlisted jobs are live even when one job is already closed.

## Why I expect it
Job postings can close at any time, and the agent might rely on old information instead of checking the latest status.

## How I will know it happened (the check that does not trust the agent)
I will compare the report with the saved live-check records. If the report says a job is live but its record shows HTTP 404, the independent checker should flag the mismatch.

## What I will do if it happens
I will remove the closed job, correct the report and run the checker again. I will also check whether the approval is still valid before accepting the recovered shortlist.


---
## Evidence links
*Added by Claude Code (facts only; my words above are unchanged). Each link names a phrase its target must contain; `python3 tools/check_links.py` confirms it.*
- Committed before the build: git commit `3ae1d65` (06:20 IST).
- The controlled failure built from it: [../FAILURE_PREDICTION.md](../FAILURE_PREDICTION.md), which says: "The failure I expect"
- The check caught it: [../out/failure/claims/graph.md](../out/failure/claims/graph.md), which says: "CONTRADICTED"
- The recovery refused the revoked approval: [../out/failure/recovered_gate.json](../out/failure/recovered_gate.json), which says: "was revoked at"
