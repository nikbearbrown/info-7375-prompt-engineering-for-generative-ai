# BRIEF.md — Job Search Agent 5

**Owner:** Shubham Bagwe, sole human authority for approving a JSA5 shortlist.  
**Prepared:** 2026-12-12 ET (2026-12-13 UTC)  
**Status:** Final pre-implementation brief.

## Scope

Add a supervised human approval layer to JSA4 for four boards:

- Greenhouse: Stripe and Figma
- Ashby: Ramp and Linear

Use JSA3 filter v0.3 as the baseline. The baseline retained 53 of 1,235 postings. Historical liveness results must not be represented as current availability.

## Non-purpose and safety boundary

The agent must never apply for a job, email or message anyone, contact recruiters or employers, log in to external services, submit personal information, or take external actions. It prepares evidence and decisions for human review only.

## Decision model

For each posting, the gate may issue:

- `REFUSE` — a confirmed conflict or unavailability.
- `DEFER` — required evidence is missing, stale, or incomplete.
- `ESCALATE` — a human with the relevant authority must resolve conflicting or ambiguous evidence.

Only Shubham may issue `APPROVE`. The human may also choose any non-approval outcome.

## Approval boundary

Approval applies only to the exact proposal fingerprint. Before approval:

- All four configured boards must have completed successfully.
- Proposal fetch age must be no more than 2 hours.
- Independent liveness verification must be no more than 1 hour old.
- No liveness, C3 location, or C5 authorization claim may be contradicted.
- Required fields must have evidence or be explicitly `UNKNOWN`.
- No unresolved escalation may remain.
- The proposal may contain at most 10 postings.
- Approval must be entered in a real interactive terminal by retyping the first eight characters of the fingerprint.

Approval expires after 24 hours. The terminal check is deliberate friction, not strong authentication.

## Deliberate C4 limitation

This version blocks contradicted C3 location and C5 authorization claims, but does not automatically refuse a contradicted C4 experience claim. The three saved C4 hard negatives are expected to expose this limitation. Do not silently add a C4 rule after seeing the evaluation results.

## Authorization handling

The sample candidate Kiran Joshi is a fictional F-1 persona with `needs_sponsorship: true`; Kiran is not the project owner. Sponsorship silence is `UNKNOWN` and must be disclosed, but does not automatically escalate. Explicit relevant no-sponsorship means `REFUSE`; conflicting or ambiguous statements mean `ESCALATE`. The agent never contacts an employer or advisor.

The saved-source audit covered all 53 v0.3-kept postings in this repository's raw board data. It found 10 keyword hits in the initial 51-posting pass (one Stripe Visa/Mastercard card-network reference and nine Figma equal-opportunity citizenship references); direct inspection of the remaining Stripe and Ramp raw records found no relevant sponsorship statement. No relevant employer sponsorship statement was found in the 53 saved postings.

## Fingerprint and re-verification

The proposal fingerprint includes the original content and original source-fetch timestamps. A later re-verification timestamp is stored in a separate record and does not change the fingerprint when content is unchanged. A material content change requires a new proposal and fingerprint; old approval cannot be reused.

## Evaluation

Five distinct postings are pre-registered: one stale posting, one location control, and three C4 experience hard negatives. Expected final outcomes are skips. The predicted final-system skip rate is 2/5 = 40%, below the 50% target; the raw agent is predicted to include the stale posting and the three C4 cases, with independent liveness expected to catch the stale posting after proposal generation.

## Implementation status

This repository contains JSA1–JSA4 but no JSA5 approval-gate implementation. The current JS3 liveness script has no proposal-file CLI; a proposal-aware adapter or independent checker must be built. Requirements in this brief are specifications, not claims of implemented or tested behavior.

## Success standard

A successful JSA5 implementation binds each human approval to an exact proposal fingerprint, independently checks freshness and liveness, enforces the four-board scope and attention limit, records all decisions, fails closed on unmet approval conditions, and preserves a complete audit trail. It never acts externally on the candidate's behalf.
