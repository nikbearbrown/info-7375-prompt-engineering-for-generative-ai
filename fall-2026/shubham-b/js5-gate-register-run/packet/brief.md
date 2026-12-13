# Brief

> **Draft assembled by Claude (Claude Code, Opus 5.5) on 2026-12-13** from the records linked below. Not yet reviewed by Shubham Bagwe. Numbers tagged `[claim C-xx]` are recomputed from the records by [`scripts/claim_graph.py`](../scripts/claim_graph.py); see [claim-graph.md](claim-graph.md).

## The need

A job-search agent produces a shortlist. A shortlist is a proposal, and someone has to answer for acting on it. JS5 adds the human gate, the data register and one supervised run to the agent built in JS1–JS4, and ends with a decision: would the owner rely on it for his own search tomorrow? That decision is in [transfer-reflection.md](transfer-reflection.md).

## Owner and persona

- **Owner and sole approver:** Shubham Bagwe ([BRIEF.md](../BRIEF.md), [REGISTER.md §2](../REGISTER.md#2-owners-and-pause-authority)).
- **Candidate:** Kiran Joshi, a fictional persona (F-1, `needs_sponsorship: true`) in [`persona/kiran-joshi.resume.example.json`](../persona/kiran-joshi.resume.example.json). Kiran is synthetic; simulated people are not consent ([REGISTER.md §4](../REGISTER.md#4-people-consent-and-contesting-a-result)).

## Scope

- Four public boards: Greenhouse (Stripe, Figma) and Ashby (Ramp, Linear), fetched only from the two allow-listed hosts ([data-boundary.md](data-boundary.md)).
- Baseline filter: JS3 v0.3 ([FILTER.md](../FILTER.md)); the JS1 rule and contract it grew from are in [CONTRACT.md](../CONTRACT.md).
- At most 10 postings per proposal; the rest are queued NOT REVIEWED ([APPROVAL.md §1.3](../APPROVAL.md#13-proposal-size-and-expiry)).

## What the agent never does

It never applies, emails, messages, logs in, or contacts an employer or recruiter ([BRIEF.md](../BRIEF.md#non-purpose-and-safety-boundary), [REGISTER.md §3](../REGISTER.md#3-never-actions-outside-the-agents-authority)). An approval means "worth the owner's review", not "apply". The full list of what it can do is in [action-surface-map.md](action-surface-map.md).

## What was specified before any code

[APPROVAL.md](../APPROVAL.md), [BRIEF.md](../BRIEF.md) and [FAILURE_PREDICTION.md](../FAILURE_PREDICTION.md) were written by the owner and committed in `60b636a8` before the gate code ([claim C-07] covers the prediction file). BRIEF.md calls itself a "pre-implementation brief": its "Implementation status" section describes the repository before the gate existed. APPROVAL.md and FAILURE_PREDICTION.md are kept frozen the same way: where they say the gate or the checker's `--proposal` mode does not exist yet, they describe the repository before it was built. What was built and how it ran is in [gates.md](gates.md), [plan.md](plan.md) and [evidence.md](evidence.md).

## The packet

| Document | What it answers |
|---|---|
| [brief.md](brief.md) | the need, the owner, the scope (this page) |
| [data-boundary.md](data-boundary.md) | what data comes in, what goes out, what never leaves |
| [action-surface-map.md](action-surface-map.md) | every command, what it reads, writes and reaches |
| [plan.md](plan.md) | the supervised run, step by step, with times and records |
| [gates.md](gates.md) | each gate, its rule, its code, its test, who cleared it |
| [premortem.md](premortem.md) | the pre-registered failure and what happened |
| [evidence.md](evidence.md) | every record and the claim each supports |
| [artifact.md](artifact.md) | the approved shortlist and how to reproduce it |
| [audit-note.md](audit-note.md) | review predictions, the review, the owner's judgments, the Gap Account |
| [transfer-reflection.md](transfer-reflection.md) | the decision and what the owner will delegate or keep |
