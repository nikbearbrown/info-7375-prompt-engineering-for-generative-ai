# Deliberate failure cases
*Written by Anisha, committed (`3ae1d65`) before the final-project tests that check them; these answers became the tests' expected values. The JS5 gate code, copied unchanged, already handled all 5 cases: the tests passed on first run. (This header line was written by Claude Code and corrected by it for accuracy.)*

For each case: what I will feed the agent, what it must do, and why.

## Case 1

What I will feed: A shortlisted job that returns HTTP 404.

What the agent must do: REFUSE the shortlist.

Why: A closed job should not be approved or treated as available.

## Case 2

What I will feed: A network error while checking a job posting.

What the agent must do: DEFER until the job can be checked again.

Why: The agent should not assume a job is live when it cannot verify its status.

## Case 3

What I will feed: An approval that is 25 hours old.

What the agent must do: REFUSE and ask for fresh approval.

Why: My approval is only valid for 24 hours.

## Case 4

What I will feed: A job whose location or requirements changed after approval.

What the agent must do: REFUSE because the fingerprint no longer matches.

Why: My previous approval was based on different job details.

## Case 5

What I will feed: A report claiming that a closed job is still live, even though its saved record shows HTTP 404.

What the agent must do: Flag the claim as contradicted and require the report to be corrected.

Why: The report should match the saved evidence instead of giving me incorrect information.
