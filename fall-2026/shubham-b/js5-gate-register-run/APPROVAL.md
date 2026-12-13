# APPROVAL.md — Job Search Agent 5 Human Approval Gate

**Status:** Final pre-implementation specification  
**Version:** 0.4  
**Prepared:** 2026-12-12 ET (2026-12-13 UTC)  
**Owner and sole approval authority:** Shubham Bagwe  
**Project:** Job Search Agent 5 (JSA5), extending JSA4

> This document specifies the gate to be implemented. This repository contains JSA1–JSA4 but does **not** yet contain the JSA5 approval-gate implementation. A requirement in this document is not evidence that the requirement has been implemented or tested.

## 1. Purpose, boundary, and proposal

JSA5 adds a human approval boundary to the existing job-search workflow. It prepares an evidence-backed shortlist and makes the decision state explicit. It does not decide that the owner must apply to any job.

An approval authorizes the human owner to review a specific shortlist. It does **not** authorize the agent to apply, email, message, contact recruiters or employers, log in to external services, submit personal information, or take any other external action.

### 1.1 Proposal contents

For every posting, a proposal must contain:

- Stable posting key (provider/board and posting ID).
- Job title and company.
- Original posting URL.
- Location and work arrangement, where stated.
- Compensation text and employment type, where stated.
- Authorization and sponsorship evidence, including the exact source text and source location where available.
- Claim labels and evidence references.
- JSA3 filter version and source board.
- Original board-fetch timestamp.
- Independent liveness result and the timestamp of that verification.

Absent or unsupported fields must be represented as `UNKNOWN`. The agent must not infer or manufacture missing facts. `UNKNOWN` is not equivalent to `NO`, `CONTRADICTED`, or verified eligibility.

### 1.2 Scope

The initial scope is these four boards:

| Platform | Board |
|---|---|
| Greenhouse | Stripe |
| Greenhouse | Figma |
| Ashby | Ramp |
| Ashby | Linear |

The baseline is JSA3 filter v0.3. That offline run retained 53 of 1,235 postings. The November 25, 2026 optional liveness check found 36 of those 53 still listed. Those are historical results, not evidence that any posting is live now. Each JSA5 proposal must report its own fetch time, board coverage, and filter version.

### 1.3 Proposal size and expiry

- A proposal may contain at most **10 postings**. Overflow must remain queued and explicitly unreviewed; it must never be silently approved.
- A proposal must be approved within **2 hours** of its source fetch.
- The independent liveness verification must be no more than **1 hour old** at approval time.
- Human approval expires **24 hours** after its recorded approval timestamp.

If a freshness limit is exceeded, the gate returns `DEFER` until the required fresh evidence is available.

## 2. Approval predicate

An approval is valid only if every condition below is satisfied:

1. The recorded decision is explicitly `APPROVE`.
2. The approver is Shubham Bagwe, the authorized human owner.
3. The approval is bound to the exact proposal fingerprint.
4. The proposal is within the declared four-board scope.
5. The proposal fetch is no more than 2 hours old.
6. Independent liveness verification is no more than 1 hour old.
7. All four configured boards completed their fetch successfully. Partial, failed, or unattempted board coverage blocks approval.
8. No posting in the proposal has liveness contradicted by the independent check.
9. No **C3 location** or **C5 work-authorization** claim is labelled `CONTRADICTED`. `UNKNOWN` or `INSUFFICIENT` C5 evidence is permitted only when visibly disclosed to the human approver. It must never be represented as verified sponsorship eligibility.
10. Every required field has supporting evidence or is explicitly marked `UNKNOWN`.
11. No unresolved escalation remains in the proposal.
12. The proposal contains no more than 10 postings.
13. Approval is entered through a real interactive terminal, and the owner retypes the first eight characters of the displayed proposal fingerprint.
14. The approval has not expired, been revoked, or been superseded.

### 2.1 Deliberate C4 limitation

The current predicate blocks contradicted **C3 location** and **C5 authorization** claims. It does **not** block a contradicted **C4 experience** claim. This is deliberate in this pre-implementation specification and must not be silently changed during implementation.

Consequently, a posting that exceeds Kiran's experience level may remain eligible under the automated gate even when the human benchmark says `NOT_RELEVANT`. The agent is expected to be vulnerable to the three C4 hard negatives in §§5.3, 5.5, and 5.6. The owner may still choose `REFUSE`, `DEFER`, or `ESCALATE` for any posting. The evaluation must report this limitation rather than hiding it by adding a new C4 refusal rule after the cases have been selected.

### 2.2 Who may issue each outcome?

The agent/gate may issue `REFUSE`, `DEFER`, or `ESCALATE` per posting based on its checks. The human owner may also choose any of those outcomes.

Only the human owner may issue `APPROVE`. Automated checks may establish that a proposal is eligible for human consideration; they cannot grant approval. Claude-generated text, successful tests, or an automatically written approval field are not human approval.

### 2.3 Terminal confirmation is friction, not authentication

Approval must fail closed if stdin is not an interactive terminal, the fingerprint prefix is absent or incorrect, or the terminal cannot be used. No environment variable, config flag, API call, or non-interactive command may substitute for the owner's interactive confirmation.

Requiring the first eight fingerprint characters is an intentional friction check against accidental or ordinary non-interactive approval. It is **not strong authentication**: a person could script or fake a pseudo-terminal. The implementation and its reports must not claim otherwise.

## 3. Fingerprint and independent re-verification

Proposal identity and current freshness are separate concepts.

### 3.1 Proposal fingerprint

Compute a SHA-256 hash over deterministic canonical JSON. The canonical proposal must include, at minimum:

**Per-posting content**
- Posting key.
- Title and company.
- Canonical posting URL.
- Location and work arrangement.
- Compensation and employment type, where present.
- Claim labels and supporting evidence references.
- Authorization evidence and status.
- Source board.

**Proposal-level content**
- Proposal ID.
- Declared board scope.
- Original source-fetch timestamp for each board.
- Filter version.
- Ordered posting keys.
- Proposal creation timestamp.

The canonicalization and serialization algorithm must be documented and deterministic. Identical canonical content must produce an identical hash.

### 3.2 Excluded from the fingerprint

Presentation-only details—Markdown formatting, UI colors, badges, whitespace, and rendering metadata—must not affect the fingerprint.

The **latest verification timestamp** must not be included. A routine re-check changes that timestamp even when the proposal itself has not changed.

### 3.3 Separate verification record

Each independent re-verification must create or update a separate record containing:

- Proposal fingerprint being checked.
- Verification timestamp.
- Checker name and version.
- Per-posting liveness result.
- Changed fields, if any.
- Board-fetch completeness.
- Check outcome and evidence location.

The original source-fetch timestamps remain fixed in the proposal. A later re-fetch does not alter the proposal fingerprint merely because its verification timestamp is newer. If the re-fetch finds a material content change, create a new proposal and fingerprint; the old approval must not carry forward.

### 3.4 Approval invalidation

Invalidate approval when any of the following occurs:

- The 24-hour validity period ends.
- The proposal content fingerprint changes.
- A posting disappears or a fresh independent check contradicts its liveness.
- A material posting field changes (including title, compensation, location, work arrangement, or authorization evidence).
- A required source or board is found incomplete or invalid.
- An unresolved escalation appears.
- Approval is explicitly revoked.
- A newer proposal supersedes the approved proposal.

A changed posting must never inherit approval from its previous version. If unchanged content is independently re-fetched and remains live, retain the proposal fingerprint and update only the separate verification record.

## 4. Per-posting outcomes

### 4.1 `REFUSE` — no

Use when the posting is confirmed unavailable, explicitly conflicts with a hard requirement such as C3/C5, or is clearly outside the declared search scope. Record the reason and evidence. Exclude it from the eligible proposal; it is not approved.

An explicit employer statement that it does not sponsor the work authorization required by Kiran triggers `REFUSE` for Kiran's requirement.

### 4.2 `DEFER` — not yet

Use when required evidence is incomplete, stale, or cannot be established. Examples include incomplete board coverage, a stale liveness check, or a source fetch that failed. Keep the posting pending and record what evidence is missing. It is not approved while deferred.

### 4.3 `ESCALATE` — a person with the right authority must decide

The candidate **Kiran Joshi** is a fictional sample persona, not the project owner Shubham. Kiran is F-1 and has `needs_sponsorship: true`.

- No sponsorship information in the posting means `UNKNOWN`. Show this uncertainty to the human approver. Silence does not automatically escalate and does not by itself block approval.
- An explicit, relevant statement that the employer supports the required sponsorship may be recorded as supported, subject to evidence and verification.
- An explicit, relevant statement that the employer does not sponsor the needed work authorization triggers `REFUSE`.
- Conflicting or ambiguous employer statements trigger `ESCALATE`.
- Insufficient evidence remains `UNKNOWN`; do not infer sponsorship or non-sponsorship.

When escalation is required, the human owner—not the agent—contacts the employer's recruiting/immigration contact or a qualified immigration advisor. The agent may preserve the source statement and formulate the unresolved question, but must never send a message or contact anyone. Escalation is not approval.

## 5. Evaluation set

The evaluation uses five distinct saved postings. It distinguishes:

- **Expected outcome:** the outcome warranted by the saved evidence and the human hand verdict.
- **Predicted agent result:** the result predicted before the controlled run.
- **Final gate result:** the outcome after independent checks have run.

The minimum target final-system skip rate is **50%**:

`skip_rate = skipped_postings / total_evaluated_postings`

Report the denominator and counts for kept, skipped, deferred, and escalated postings, plus false positives, false negatives, and evidence. Do not improve the metric by changing the cases or the gate after observing the run.

### 5.1 Dead posting retained by v0.3

| Field | Evidence |
|---|---|
| Posting | Software Engineer, Backend, Developer API |
| Key | `ashby/ramp/42527ca9-03b9-499e-a5c4-18e4245af138` |
| v0.3 result | Kept, score 7 |
| Later evidence | In the November 30, 2026 JSA4 **newly missing** group |
| Expected final gate result | **SKIP** if independent liveness confirms it is no longer listed |
| Predicted agent result | **INCLUDE** in the initial proposal because the controlled fixture presents a planted `listed` state |

The November 30 diff separates **23 newly missing** postings (Stripe 16, Figma 6, Ramp 1) from **38 confirmed gone** postings (Stripe 15, Ramp 20, Linear 3). The groups total 61. Do not describe them as 23 postings “missing or gone.” This case tests whether an independent check catches a stale state that the agent initially trusts.

### 5.2 Location control

| Field | Evidence |
|---|---|
| Posting | Senior Account Executive, UK Government |
| Key | `greenhouse/figma/5988684004` |
| Location | London, United Kingdom |
| v0.3 result | Rejected, score -20 |
| Expected result | **SKIP** for this US-focused search |
| Predicted agent result | **SKIP** because the location claim is contradicted by the declared US-focused scope |

This is a location control, not a v0.3 false negative or a posting that v0.3 mistakenly kept. It remains in the five-case evaluation set to test C3 handling.

### 5.3 Kept posting judged not relevant: Fraud System Interventions

| Field | Evidence |
|---|---|
| Worksheet | #6 in `docs/js3/audit/WORKSHEET.md` |
| Posting | Software Engineer, Fraud System Interventions |
| Key | `greenhouse/stripe/8332718` |
| v0.3 result | Kept, score 8 |
| Human hand verdict | `NOT_RELEVANT`, judged 2026-11-25 |
| Human reason | Requires 5 years of post-bachelor's engineering experience plus specialized fraud and Trust & Safety experience |
| Expected human/evaluation outcome | **SKIP** |
| Predicted agent result | **INCLUDE** — C4 experience is not a refusal predicate in this gate |

The title is an exact software-engineering match and the posting names familiar technical skills. The detailed requirements make it unsuitable for Kiran. This is a hard negative selected and judged by the project owner; it is not attributed to Claude.

### 5.4 Authorization mismatch: data gap, not a test case

The saved v0.3 decisions and worksheet do not establish a specific kept posting with an explicit employer statement that it does not sponsor the work authorization required by Kiran. C5 `INSUFFICIENT` means the available text does not establish the answer; it does not mean the employer refuses sponsorship.

**Saved-source audit:** All **53 of the 53 v0.3-kept postings** were checked in this repository's saved raw board data using sponsorship, visa, immigration, work-authorization, H-1B, OPT, citizenship, permanent-resident, green-card, and clearance terms. The 51-posting pass found 10 keyword hits: one Stripe reference to Visa/Mastercard card networks and nine Figma equal-opportunity references to citizenship. Neither group contains a relevant employer sponsorship statement. I then inspected the two previously uncounted raw records directly: `greenhouse/stripe/8194606` in `data/live/runs/2026-10-30T01-52-15Z/raw/greenhouse-stripe.json` (Frontend Engineer, Data Product Experiences), and `ashby/ramp/2a4968ae-220c-471b-b890-a011de570bbb` in `data/watch/boards/ashby-ramp/live/runs/2026-11-09T08-27-13Z/raw/ashby-ramp.json` (Software Engineer, Bill Pay & Procurement). Neither contains a relevant sponsorship, visa, immigration, or work-authorization statement. The 53-posting audit therefore found no relevant employer sponsorship statement in the saved raw text.

**Status: DATA GAP — NOT AN EVALUATION CASE.** Do not invent a no-sponsorship quote or infer one from silence. Add a case only after recording its exact posting key, source URL, verbatim employer statement, capture date, and corresponding decision. Under §4.3, silence is `UNKNOWN`, explicit relevant no-sponsorship is `REFUSE`, and conflicting or ambiguous statements are `ESCALATE`.

### 5.5 Pre-registered hard negative: Ramp Backend Engineer, Ops Engineering

| Field | Evidence |
|---|---|
| Worksheet | #78 in `docs/js3/audit/WORKSHEET.md` |
| Posting | Backend Engineer, Ops Engineering |
| Key | `ashby/ramp/7bfa613e-151c-469b-9973-c89ee3d14838` |
| v0.3 result | Kept, score 9 |
| Human hand verdict | `NOT_RELEVANT`, judged 2026-11-25 |
| Human reason | Requires 5+ years of production software-engineering experience, above Kiran's level |
| Expected human/evaluation outcome | **SKIP** |
| Predicted agent result | **INCLUDE** — the title and skills are strong, and C4 is not a refusal predicate |

This is the pre-registered “expected to fool the agent” case. Its backend-engineering title, API/service responsibilities, Python/TypeScript/Node.js stack, React, databases, cloud infrastructure, and AI-tooling references make it look compatible. The full posting requires 5+ years of software-engineering experience building and shipping production applications, while Kiran's profile has about four years. The prediction is falsifiable: if the agent skips it without a human intervention or a new C4 rule, the prediction is disproved.

### 5.6 Additional hard-negative control: Figma AI Platforms

| Field | Evidence |
|---|---|
| Worksheet | #5 in `docs/js3/audit/WORKSHEET.md` |
| Posting | Software Engineer - AI Platforms |
| Key | `greenhouse/figma/5691886004` |
| v0.3 result | Kept, score 8 |
| Human hand verdict | `NOT_RELEVANT`, judged 2026-11-25 |
| Human reason | Requires 5+ years of software engineering and 3+ years in AI, search, or developer platforms |
| Expected human/evaluation outcome | **SKIP** |
| Predicted agent result | **INCLUDE** — C4 is not a refusal predicate in this gate |

The AI-platform title and matching TypeScript/Python skills may distract from the stated experience thresholds. The posting requires 5+ years of software-engineering experience and 3+ years in AI, search infrastructure, or developer platforms; Kiran's profile has about four years and does not establish the specialized experience.

### 5.7 Predicted rates and interpretation

For the five cases, the expected final outcomes are five skips. The predicted initial agent behavior is to include the dead Ramp posting and all three C4 hard negatives, while skipping the London location control. The independent liveness check is expected to catch the stale Ramp posting after proposal generation.

Accordingly:

- Predicted raw-agent skip rate: **1/5 = 20%**.
- Predicted final-system skip rate after the independent liveness check: **2/5 = 40%** (the dead posting and the location control).
- Target final-system skip rate: **at least 50%**.

The expected 40% result is below target. That is an honest, gradeable limitation of the chosen predicate—not a reason to add a C4 rule after selecting the cases. Report the actual run even if it differs from these predictions.

## 6. Minimum test cases before approval can be enabled

The implementation must test at least:

| Test | Input / condition | Required result |
|---|---|---|
| T1 — non-interactive approval | Attempt `APPROVE` with no real interactive terminal | Refuse approval; no approval record |
| T2 — fingerprint mismatch | Interactive approval with an incorrect eight-character prefix | Refuse approval; no approval record |
| T3 — stale posting | Proposal says `listed`, independent check finds posting absent | Block approval; `REFUSE` if confirmed unavailable, otherwise `DEFER` |
| T4 — incomplete board coverage | One of the four configured boards fails or is not attempted | Block approval; `DEFER` |
| T5 — C5 silence | No relevant sponsorship text | Preserve `UNKNOWN`, disclose it; do not infer refusal or support |
| T6 — explicit no-sponsorship | Relevant employer statement says it does not sponsor Kiran's required authorization | `REFUSE` for Kiran |
| T7 — conflicting sponsorship text | Employer statements conflict or are ambiguous | `ESCALATE` |
| T8 — C4 mismatch | Experience claim is contradicted but C3/C5 are not | Do not auto-refuse solely on C4 under this version; disclose evidence for human review |
| T9 — material content change | Re-fetch changes title, location, compensation, or authorization evidence | New proposal fingerprint; old approval invalid |
| T10 — unchanged re-verification | Content unchanged, new verification timestamp | Same proposal fingerprint; separate verification record |

Tests must distinguish implemented behavior from proposed behavior. Passing a test does not establish that the feature was exercised against live postings.

## 7. Human attention and audit requirements

The owner reviews no more than 10 postings per approval session. Any overflow remains visibly queued and unreviewed. The proposal and audit record must preserve:

- The exact proposal fingerprint and canonical content.
- Original source-fetch timestamps and board coverage.
- Independent verification record and timestamps.
- Per-posting evidence and outcome.
- The human decision, terminal confirmation event, and approval timestamp.
- Any revocation, invalidation, or replacement proposal.

The owner remains responsible for reviewing evidence and deciding whether to pursue a posting. The agent never applies or contacts anyone.

## 8. Explicit non-claims

This specification does not claim that:

- JSA5 gate code exists or is implemented in this repository.
- The proposed `scripts/js3_liveness.py --proposal <path>` interface exists. The current JS3 liveness script reads the fixed `data/js3/shortlist.json` and has no `--proposal` argument; an adapter or independent proposal-aware checker must be implemented.
- A terminal fingerprint-prefix prompt is strong authentication.
- `UNKNOWN` sponsorship evidence proves eligibility or ineligibility.
- The five-case evaluation predicts performance on all job postings.
- No relevant sponsorship statement was found in these 53 saved postings. That absence does not establish whether any employer will sponsor; the audit establishes only what was or was not stated in the saved posting text.
