# Demo narration
*Written by Anisha, in my own words. Read aloud by the macOS voice "Samantha" (synthetic) because I had a cough on recording day, 2026-12-21. The headings are Claude Code's.*


## Step 1 · What it is

Hi, I'm Anisha Gaikar. For my final project, I built a supervised job-search agent.

As a student, I know how time-consuming it can be to visit different company websites and search for relevant jobs. I wanted to make that process easier without giving the agent complete control.

I used a fictional applicant named Nadia Okafor, who is looking for data and analytics roles. This allowed me to test the agent without using my real personal information.

## Step 2 · The loop, its stops and the budget

The agent collects public job postings from five companies: Klaviyo, Datadog, Stripe, Lyft and Palantir.

It checks previous memory, identifies changes, filters postings and prepares a shortlist.

I limited the shortlist to five jobs and set a target of skipping at least half the candidates.

If a posting is closed, the gate should refuse it. If the agent cannot verify its status, it should defer instead of guessing.

I wanted fewer, more useful recommendations rather than a long list of irrelevant jobs.

## Step 3 · Tools and permissions

The agent uses public APIs, Python scripts, local memory and an approval gate.

I allowed it to collect and organize public job information, but not to apply for jobs, contact recruiters or access private accounts.

I also defined what information it can retain and when unnecessary data must be deleted.

Some of these boundaries are written policies and are not fully enforced by the code. I documented that limitation.

## Step 4 · The human gate, live

During my initial run, I approved a shortlist of four jobs. However, the gate refused it because three jobs were marked as must-skip.

Instead of bypassing the gate, I narrowed the shortlist to the Stripe Data Analyst Intern position, which the gate approved.

The reviewer also found that the earlier approval process could record approval before I had actually seen the proposal.

After the fix, I could review the proposal and its fingerprint before entering my confirmation.

This gave me more control over exactly what I was approving.

## Step 5 · The controlled failure and recovery

This was the most interesting part of my project.

I predicted that the agent might use outdated memory and incorrectly report that all shortlisted jobs were still available.

To test this, I added a closed Lyft posting to a copy of the approved shortlist. The posting had an HTTP 404 response, but the report claimed both jobs were live.

The checker detected one contradiction. The gate refused the proposal and revoked my earlier approval.

I then removed the closed job, corrected the report and ran the checker again. This time, there were zero contradictions.

But the gate still refused the recovered proposal.

Even though the fingerprint matched the original proposal, my previous approval had been revoked.

I learned that restoring the original proposal does not mean restoring its approval. Otherwise, the agent could bypass human review after a failure.

I reviewed the proposal again, verified its live status and provided fresh approval.

The final sequence was APPROVE, REFUSE, REFUSE and APPROVE.

This showed that fresh approval was actually enforced in the tested scenario.

## Step 6 · The evaluation: honest limits

The agent agreed with 17 out of 20 development labels and 10 out of 12 held-out labels.

Initially, these results looked good. But when I looked more closely, the combined keep precision was only 25 percent, and the held-out keep precision was zero.

I realized that skipping many jobs does not necessarily mean the agent is good at finding suitable ones.

The reviewer identified ten concerns. I prioritized two approval-related fixes and documented the remaining limitations.

I also tested four offline commands from a clean GitHub clone myself. No independent stranger was available, and I did not repeat the complete live workflow.

## Step 7 · My decision

My final decision is NARROW.

I would use this agent to collect and organize job postings, but I would not trust it to make independent application decisions.

Claude Code helped with implementation and testing.

My role was to review the evidence, define boundaries, make predictions, provide approvals and decide what was acceptable.

The biggest thing I learned is that a successful agent is not just one that completes a task. It should also know when to stop and when to ask for human approval.

I would rather have an agent with limited capabilities that I can understand and supervise than one that makes decisions I cannot trust.

Thank you.