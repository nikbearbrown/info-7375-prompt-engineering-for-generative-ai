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

*[Commits, added by Claude Code: my REGISTER and prediction `5c8f47f` (before the trigger); trigger and checker code `ce063bd`; my runs of the failure and recovery `b661023`.]*

## Sitting 4 (2026-12-14): review and improvements

I read the review and compared the findings with my predictions and the facts the reviewer could not see. I accepted the genuine findings and marked some as partly genuine. I chose to fix findings #3 and #4 because an old live record should not be trusted and the report should mention when the job was checked. I judged 6 findings as genuine and 4 as partly genuine. I had not thought about how an old live-check record could make the report misleading even if the job was active when it was first checked.

*[Commits, added by Claude Code: my review prediction `36231c6` (before the review); the review `dd4bb49`; my judgments `de44047`; tests for #3/#4 `67fe359`, the fix `6d43333`, my re-runs `610eab1`.]*

## Sitting 5 (2026-12-14): final decision and sign-off

I decided to NARROW the agent because it can save me time but still makes mistakes when filtering jobs and checking requirements. I would use it to collect and organize job postings, but I would make the final decisions myself. I signed off on this limited use and listed the things that were not checked. The agent kept two FP&A Analyst jobs that I had marked as skip, and the gate refused the original three-job shortlist. This showed me why human review is still necessary and why I chose NARROW.

*[Commit, added by Claude Code: my brief, decision and sign-off `6f48394`.]*

## Sitting 6 (2026-12-14): after the strict self-audit

The self-audit showed that some of my answers needed more explanation and that my deletion promise was not realistic because I do not control the instructor's GitHub repository. I changed my decision about work authorization because the student office cannot decide eligibility for a fictional person.

Identity verification, work authorization checks, personal data detection and complete enforcement of privacy rules are still unresolved. I decided to keep the agent limited to collecting and organizing jobs with human review.

*[Commits, added by Claude Code: my post-audit answers `30057d3`; my review of the recovery `f24dcec`.]*


## Sitting 7 (2026-12-14): trying to fool my agent, and final fixes
I tried three fake job postings using misleading experience requirements, an unusual job title and a misleading location. None fooled the agent, and two of my predictions were wrong. I learned that the filter performed better than I expected, but the FP&A Analyst results show that it can still make mistakes.

I changed Claude's suggestion of asking the international student office because Nadia is fictional, and I should decide based on her defined profile.

The typed-name approval does not verify identity, and the citizenship fix might still miss a genuine requirement. These issues are still unresolved.

*[Commits, added by Claude Code: my fool-the-agent predictions `5782c1e` (before running), my run `6b1d5c9`; my register fixes `3667c5c`; my sign-off changes `62d8a96`; my Gap Account `96c5d62`.]*
