# 01 · Brief
*Written by Anisha.*


## The need

Searching for relevant jobs takes a lot of time because many postings are unrelated, require more experience or are already closed. I want an agent that reduces the time spent searching and helps me focus on suitable data analyst and business intelligence roles.

## Who owns it

I own the decisions made in this project. Claude Code helps me build and test the agent, but I decide its rules, approve the shortlist and determine when it should stop.

## Who is affected

The main user is the job seeker, represented by the fictional persona Nadia Okafor. Employers and recruiters may also be affected if their postings are incorrectly classified or their personal information is collected.

## What success looks like

Success means collecting postings from approved public job boards, filtering unsuitable jobs and producing a shortlist supported by evidence. The agent should skip at least half of the postings, respect my review limit of five jobs and refuse or defer when approval requirements are not met. Its reports should match the saved evidence.

## What it is not for

The agent is not meant to apply for jobs, contact recruiters, log into accounts or make final employment and work authorization decisions. It should support my decisions rather than replace them.

## What would make it inappropriate

It would be inappropriate if the agent collected private personal data, bypassed approval, reported closed jobs as active or assumed work authorization without enough information. I would stop using it if I could not trust its evidence or control its actions.

## What changed since my October pitch, and why

My initial goal was to reduce the manual work involved in searching for jobs. During JS4 and JS5, I learned that finding jobs is only one part of the problem. The agent also needs reliable evidence, memory, approval rules and human supervision.

In JS5, the agent kept two FP&A Analyst jobs that I considered unsuitable, and the gate refused the original three-job shortlist. This showed me that the filter can still make mistakes. I decided to narrow the final project to collecting, filtering and organizing jobs with human review instead of allowing autonomous decisions.


---
## Evidence links
*Added by Claude Code (facts only; my words above are unchanged). Each link names a phrase its target must contain; `python3 tools/check_links.py` confirms it.*
- What it may and may not do: [03-action-surface-map.md](03-action-surface-map.md), which says: "the agent never applies"
- The persona is fictional: [../persona/resume.json](../persona/resume.json), which says: "Nadia Okafor"
- My JS5 approval rules, carried over: [../APPROVAL.md](../APPROVAL.md), which says: "Only I should be allowed to approve the shortlist"
