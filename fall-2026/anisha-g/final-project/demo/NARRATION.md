# Demo narration
*Written by Anisha, in my own words. Read aloud by the macOS voice "Samantha" (synthetic) because I had a cough on recording day, 2026-12-21. The headings are Claude Code's.*



## Step 1 · What it is

Hi, my name is Anisha Gaikar, and this is my final project for INFO7375, Prompt Engineering and Agentic AI.

My project is a supervised job-search agent designed to reduce the time and effort required to find relevant job opportunities.

Instead of manually visiting multiple company websites, the agent collects public job postings, filters them based on the applicant's preferences, tracks changes and prepares a shortlist for human review.

For this project, I used a fictional applicant named Nadia Okafor, who is looking for data analyst, business intelligence analyst, analytics analyst and product analyst positions.

I used a fictional persona because I wanted to test the agent without exposing my actual personal information.

The goal is not to automate job applications. The goal is to support better human decisions using organized and verifiable information.

## Step 2 · The loop, its stops and the budget

The agent collects job postings from five approved public job boards: Klaviyo, Datadog, Stripe, Lyft and Palantir.

It processes the postings, compares them with previous memory, identifies changes and evaluates potential matches against the applicant's preferences.

The agent then prepares a shortlist with a maximum of five postings for human review.

I wanted the agent to skip at least half of the collected candidates rather than overwhelm me with irrelevant opportunities.

The agent must stop, refuse or defer when important conditions are not satisfied.

For example, a closed posting must be refused. If the agent cannot verify whether a posting is still available because of a network error, it should defer rather than assume the posting is live.

The shortlist limit and the five-board boundary help keep the workload manageable.

However, I also identified that the collection loop and the approval gate do not always evaluate the same candidate pool. I documented this as an unresolved limitation.

## Step 3 · Tools and permissions

The agent uses public API requests, Python scripts, local memory files, evaluation files and an approval gate.

I defined what the agent is allowed to read, write and access.

It can collect public job postings from the five approved boards, organize the information and prepare recommendations.

It cannot apply for jobs, contact recruiters, log into private accounts or make work authorization decisions on my behalf.

I also created a data boundary that distinguishes public, synthetic, internal, personal and unknown information.

My approval records are classified as personal because they contain my name and approval timestamps. I accept their public visibility in the class repository as required submission evidence.

I established a retention deadline of seven calendar days after receiving my final project grade for deleting unnecessary working data.

I also acknowledge that some permission and privacy boundaries are written policies rather than fully enforced technical controls.

## Step 4 · The human gate, live

The human approval gate is one of the most important parts of my project.

Initially, I reviewed and approved a shortlist containing four job postings.

However, the gate returned REFUSE because three of those postings were marked as must-skip in my evaluation labels.

This was important because my approval alone was not enough to override an existing safety rule.

Instead of bypassing the gate, I narrowed the shortlist to one position, the Stripe Data Analyst Intern role.

The gate then returned APPROVE.

During the technical review, another problem was identified. The earlier approval process could record approval before I had actually reviewed the proposal.

I accepted this finding and asked Claude Code to implement an interactive confirmation step.

After the fix, the proposal displays its contents and fingerprint before I enter my confirmation.

The fingerprint identifies the specific proposal that I am approving.

The gate also checks approval expiry, posting availability and other required conditions.

However, the typed approver name is not strong identity authentication. This remains a documented limitation.

## Step 5 · The controlled failure and recovery

Before running the controlled failure, I predicted that the agent might incorrectly claim that every shortlisted job was live by relying on stale memory.

I also predicted that removing the closed posting and correcting the report should eliminate the contradiction.

After the technical fixes, I personally ran four commands to test the approval and recovery process.

First, I reviewed the Stripe proposal, checked its live status and entered my approval confirmation.

At 6:43 AM Indian Standard Time, the gate returned APPROVE.

Next, I triggered a controlled failure by adding a closed Lyft posting to a copy of the shortlist.

The saved evidence showed an HTTP 404 response for that posting. However, the stale report incorrectly claimed that both shortlisted jobs were live.

The claim checker detected one contradiction.

The gate returned REFUSE because the proposal fingerprint had changed and the added posting was closed.

The original approval was also revoked.

I then removed the closed posting, corrected the report and ran the checker again.

The corrected report had zero contradictions.

However, the gate still returned REFUSE, even though the recovered proposal had the same fingerprint as the original approved proposal.

This is the most important part of my recovery test.

A matching fingerprint only proves that the proposal contents are the same. It does not prove that an earlier approval is still valid.

Once an approval has been revoked because of a failure, restoring the original proposal should not automatically restore that approval.

Otherwise, the agent could bypass human review simply by returning to its previous state.

I therefore reviewed the recovered proposal again, checked the fresh HTTP 200 response and entered a new approval confirmation.

At 6:44 AM Indian Standard Time, the gate returned APPROVE.

The complete sequence was APPROVE, REFUSE, REFUSE and APPROVE.

This demonstrated that fresh approval was enforced by the gate rather than simply suggested through a warning.

The controlled test demonstrated the expected behavior for this specific failure scenario. It does not prove that every possible failure is handled correctly.

## Step 6 · The evaluation: honest limits

I evaluated the agent using a development set of 20 postings and a held-out set of 12 postings.

For the development set, the agent agreed with 17 out of my 20 labels.

For the held-out set, the agent agreed with 10 out of my 12 labels.

At first, these agreement numbers looked encouraging.

However, most of the postings were unsuitable, so agreement alone did not demonstrate that the agent was good at finding suitable jobs.

The agent recommended only one posting in the held-out set, and that recommendation was incorrect according to my labels.

Its held-out keep precision was therefore zero percent.

Across both evaluation sets, only one of the four recommendations matched my keep labels, giving a combined keep precision of 25 percent.

This changed how I interpreted the evaluation. I realized that a high skip rate and high agreement can hide poor recommendation quality.

The reviewer also identified ten concerns about the project.

I prioritized two approval-related issues and accepted a test-first implementation approach.

Claude Code's recorded results showed seven failing regression tests before the fixes and seven passing tests afterward.

I documented the remaining concerns rather than claiming that they had all been resolved.

For reproducibility, no independent stranger was available, so I personally cloned the GitHub repository into a separate temporary directory at approximately 7:03 AM Indian Standard Time.

I ran four offline README commands without modifying the project.

However, I did not repeat the complete live workflow from the clean clone, so full end-to-end reproducibility remains unverified.

## Step 7 · My decision

My final decision is NARROW.

I would allow the agent to continue collecting and organizing public job postings from the five approved boards, with a maximum of five recommendations for human review.

I would not allow it to apply for jobs, contact recruiters, make eligibility decisions or approve its own proposals.

Claude Code helped me with implementation, testing, live data collection, technical review and documentation. 

My responsibility was to review the evaluation labels, define the boundaries, make failure predictions, examine the evidence, provide approvals and decide what behavior was acceptable.

I accepted the technical fixes that improved human control.

I modified the shortlist and my interpretation of the evaluation results when the evidence showed weaknesses.

I rejected the earlier behavior that allowed a revoked approval to be reused.

I also rejected the idea that passing a controlled failure test was enough to justify unrestricted autonomy.

My biggest learning from this course is that building an agent is not only about making it perform tasks successfully.

It is also about understanding when it should stop, how its decisions can be verified and which responsibilities must remain with the human.

I would rather have a limited agent that I can supervise and understand than a fully autonomous agent whose decisions I cannot reliably trust.

Thank you.