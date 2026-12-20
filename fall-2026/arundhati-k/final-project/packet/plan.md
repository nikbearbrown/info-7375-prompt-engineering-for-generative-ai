# Plan (packet document 4/10)

Arundhati K · INFO 7375 · Final Project · persona: fictional (see SOURCES.md)

> Skeleton written by Claude Code on 2026-12-13. The questions are quoted from the assignment brief (Chapter 15 packet
> list) and are **not** a proposed structure. Everything under **[ARUNDHATI]** is mine, in my own words. Later changes go
> under **Revisions** with a date.

**What the brief asks:** steps, dependencies, evidence on each edge, stop and refusal paths. (JS4 lesson: the step structure itself must be mine, not Claude's.)

## [ARUNDHATI] — draft 1

*My text, pasted verbatim by Claude Code; sent 2026-12-19 14:37 EST. Not committed yet.*

### 1. Steps

1. Understand the search requirements: Read my job-search preferences, target roles, locations, skills, and other constraints.
2. Create a search plan: Decide which job boards and search terms to use and what information to collect.
3. Collect job postings: Retrieve available postings from the selected sources using the permitted tools.
4. Check and normalize postings: Standardize company names, job titles, URLs, and other fields. Identify duplicates and postings that have changed or disappeared.
5. Filter and evaluate: Compare each posting against my preferences and requirements. Exclude jobs that do not meet the mandatory criteria and score the remaining opportunities.
6. Find supporting evidence: Check the original job-posting source and supporting company information. Record where each conclusion came from.
7. Check the proposed action: Validate the posting's identity, source, freshness, and complete fingerprint. Check that the evidence is sufficient and that the proposal has not changed.
8. Request human approval: Present the proposed action and supporting evidence for my review. Only I can approve it.
9. Release after approval: Continue only when the approval is valid, the proposal still matches its approved fingerprint, and the approval has not expired.

### 2. Dependencies

* The search plan requires my preferences and search constraints.
* Collection requires a valid plan and available source tools.
* Normalization requires retrieved posting data.
* Filtering requires normalized posting information and my mandatory criteria.
* Evidence collection requires a candidate posting and its source information.
* Validation requires the posting, supporting evidence, and its complete fingerprint.
* Human approval requires a complete proposal that has passed validation.
* Release requires explicit approval from me and a valid, unexpired approval record.

### 3. Evidence on each edge
Before moving between steps, the agent checks that the previous step produced the information needed by the next one.

* Search planning checks that the preferences and search constraints are complete.
* Collection checks that results came from the intended sources.
* Normalization checks that company names, posting identifiers, and URLs are usable.
* Filtering checks that the mandatory requirements are satisfied.
* Evidence collection checks that the supporting information comes from accessible sources.
* Validation checks source freshness, posting identity, evidence completeness, and fingerprint consistency.
* Approval checks that I am the authorized approver and that the proposal is the one being presented.
* Release checks that approval is still valid, has not expired, and matches the exact proposal.

### 4. Stop paths
The agent must stop when:

* Required search preferences or permissions are missing.
* A source is unavailable or returns unusable information.
* The configured tool-call or posting-processing budget is exhausted.
* No eligible postings remain.
* A posting disappears or changes during verification.
* The source cannot establish the required information.
* The company identity is ambiguous and requires human review.
* The evidence or fingerprint fails validation.
* Approval is missing, invalid, or expired.
* The proposal changes after approval.

A stopped run must not silently continue with an unverified result.

### 5. Refusal paths
The agent must refuse to:

* Invent job-posting details, company identities, or supporting evidence.
* Treat similar company names as proof that two entities are the same.
* Automatically resolve an ambiguous legal employer.
* Pass an incomplete or unsupported proposal to the approval gate.
* Accept approval from anyone other than the authorized user.
* Reuse expired approval or approval for a different proposal.
* Release an action when the posting fingerprint no longer matches.
* Bypass the permission checks or continue after a mandatory gate fails.

The agent can recommend opportunities and prepare proposals, but it must preserve human control over the final action.

## [ARUNDHATI] — draft 2 (replaces draft 1 wherever they differ)

*My text, pasted verbatim by Claude Code; sent 2026-12-19 15:24 EST. Disclosure: written from draft answers to points 1–6 that Claude Code gave me on 2026-12-19 (after I asked for samples); I reworded them and made the decisions (25 sponsor lookups per run; an ambiguous employer does not stop the run). Draft 1's steps 1–2 ("create a search plan") did not match the code: the boards are fixed.*

### 1. Sponsor check
After filtering the postings, my agent checks the sponsor status of each distinct employer. It uses the employer name from the posting and returns one of three results: `record found`, `unknown`, or `needs a person`. If there are multiple possible matches, it flags them instead of guessing.

### 2. Steps 1–2

1. The agent loads my fixed settings, including the fictional Rohan persona, JS3 filter rules v1.1, and the three approved job boards: Stripe, Figma, and Notion.
2. It collects postings from those boards. It can either fetch them live from the approved hosts or use a saved snapshot with `--seeded`.

### 3. Budgets
I limit collection to 3 board requests per run and show up to 10 postings at a time. I propose a limit of 25 sponsor lookups per run; anything beyond that is marked `not checked (budget)` rather than guessed. Approvals expire after 24 hours.

### 4. What release means
For my agent, release does not mean submitting an application. It means I can review the approved postings myself. Before showing the URLs, `act` checks that the postings still exist, their text has not changed, and the sponsor results still match. The agent never applies, emails, messages, or logs in for me.

### 5. Ambiguous employer
An ambiguous employer does not stop the entire run. The agent marks that posting as `needs a person`, shows the possible matches, and continues with the other postings. It stops the run only if a board, the dataset, or a budget check fails.

### 6. Edge checks

* Missing employer: If a kept posting has no employer name, the agent should skip it and record `no employer` as the reason.
* Sponsor result validation: A `record found` result must include one legal entity and its dataset line number. Unexpected or incomplete results should not pass through.
* Approval fingerprint: If the sponsor result changes after approval, the previous approval should no longer be valid.

> **Which draft counts:** draft 2 (my choice, "I'd use draft 2 as the base", 2026-12-19 15:26 EST). A later rewording I sent the same afternoon is not used.
> **Built vs to build** (added by Claude Code; code inspection in [evidence/logs/01-plan-claims-vs-code-2026-12-19.md](../evidence/logs/01-plan-claims-vs-code-2026-12-19.md)): the 3-request limit, allow-listed hosts, 10 per sitting, 24 h expiry and the live/text checks at act already exist (JS5 code). The sponsor-check step, the 25-lookup budget, the `no employer` skip, the `record found` validation and the sponsor part of the fingerprint check are the build.

## Revisions

### 2026-12-19 15:26 EST — draft 2 revised after the code check (my text, pasted verbatim by Claude Code)

This revision replaces draft 2's points 1–6 where they differ; it matches [the code inspection](../evidence/logs/01-plan-claims-vs-code-2026-12-19.md).

### 1. Sponsor check
The sponsor matcher is in the `sponsor/` folder, but it is not yet connected to the agent. The planned integration will check each distinct employer after filtering. It should return one of three results: `record found`, `unknown`, or `needs a person`. An ambiguous match should never be selected automatically.

> Update — December 20, 2026: The sponsor-check workflow is now implemented and evaluated. The earlier statement describes the plan at that revision, not the current project state. *(my text, pasted verbatim by Claude Code)*

### 2. Steps 1–2

1. The agent loads my fixed settings: the fictional Rohan persona, JS3 filter rules v1.1, and the three approved boards: Stripe, Figma, and Notion.
2. It collects postings from those boards, either through live requests to allow-listed hosts or from a saved snapshot using `--seeded`.

### 3. Budgets
The collector allows 3 board requests per run, and a fourth request is refused. The gate shows up to 10 postings per sitting, with the rest moved to `next_batch`. Approval expires after 24 hours. The sponsor lookup limit still needs to be decided and implemented. Failed board requests are not retried.

### 4. What release means
Release means showing me the URLs of postings that have passed the approval checks so I can open and review them myself. Before doing that, `act` checks that each posting still exists and that its text has not changed. It does not submit applications, send emails or messages, or log in to any job site.

### 5. Ambiguous employer
An ambiguous employer should be marked `needs a person` and held for manual review. It should not be treated as a verified match. The agent can continue processing other independent postings.

### 6. Edge checks

* Use synthetic D-case employers to test that similar company names are not automatically treated as the same legal entity.
* Test that a missing employer name is handled safely and does not produce a false sponsor match.
* Change a posting's text after approval and confirm that the old approval is rejected by the fingerprint check.

### 2026-12-19 15:32 EST — sponsor lookup budget (my text, verbatim)

Sponsor lookup budget: 25 distinct employers per run. Any additional employer will be marked not checked (budget) and won't receive an assumed sponsor result.
