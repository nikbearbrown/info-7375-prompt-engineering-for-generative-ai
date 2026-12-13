# FRICTIONAL: my honest log for JS5
**Written by me (Anisha) after each sitting, in my own words. Claude Code wrote only the heading and these instructions.**

*In each entry: what I tried, what happened, what I checked, what I accepted, changed or rejected from Claude, and the commit (Claude Code tells me the hash).*

## Sitting 1 (2026-12-14, early morning IST): evaluation labels and APPROVAL.md

I reviewed 20 job postings and marked 18 as skip based on location, job title and closed postings. I accepted the 24-hour approval expiry and the limit of reviewing 5 jobs at a time. I changed the escalation answer to involve the university's international student office instead of asking me. I was unsure about work authorization, so I decided the agent should not assume eligibility.

*[Commits, added by Claude Code: my labels `a7e9214`, APPROVAL.md `df60179`.]*

## Sitting 2 (2026-12-14, ~03:00–03:15 IST): my evaluation and approval runs
The agent skipped 85% of jobs and I skipped 90%, with 17 out of 20 matching decisions. The gate refused the 3-job shortlist because two jobs were on my must-skip list. I wanted to fix the citizenship false alarm because the agent was checking keywords without understanding the context. I narrowed the shortlist to only the Stripe Data Analyst Intern job.

The narrowed approval gave APPROVE for the Stripe job. I checked that changing the location or adding a requirement cancelled the approval, but adding extra spaces and line breaks did not.

*[Commits, added by Claude Code: my runs `07bb0ce`; my #12 answer `ecf08af`; the fix `9a0e037`; narrowed approval `92da884`; changed-posting check `1096a24`.]*

## Sitting 3 (2026-12-14)

I completed the register and decided to keep the data until grading is complete. I predicted that the checker would catch an incorrect claim in the report. The broken shortlist was refused, and after removing the closed job, the corrected report had zero mismatches. I accept the recovery because the original approved shortlist and fingerprint were restored. Claude also missed the fixtures folder during setup, which caused the run to stop.