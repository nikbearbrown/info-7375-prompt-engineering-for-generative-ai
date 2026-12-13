# APPROVAL.md

## 1. Purpose

This document defines the human approval process for moving job postings from the agent's KEEP results into my personal application-tracking list.

The agent's KEEP decision is a recommendation, not permission to act. No posting is approved automatically. I am responsible for reviewing the proposal and recording the final decision.

## 2. Active proposal

The active proposal is based on the December 12, 2026 JS5 run:

- **Run:** `out/js4/2026-12-12T172524/`
- **Scope:**
  - Ashby: OpenAI
  - Greenhouse: Gleanwork
  - Lever: Palantir
- **Excluded board:** `greenhouse:pavan-js2-no-such-board` because it returned no postings and is an invalid test board.
- **Original KEEP count:** 22
- **Human-reviewed exclusions:** 2
- **Revised KEEP count:** 20
- **Final breakdown:** 5 Glean, 15 OpenAI, 0 Palantir.
- **Proposal expiry:** December 13, 2026 at 17:25:24 ET, 24 hours after the run.

The two postings removed during my second-pass review are:

| Case | Posting ID | Title | Decision |
|---|---|---|---|
| S04 | `33acf0e2-5c11-46d7-9dc9-417f5537139b` | Software Engineer, IP Infrastructure | NO |
| S09 | `12342ebb-dcd4-45e2-b875-fc5447fdb7d8` | Software Engineer, Cloud Infrastructure | NO |

Both were false KEEP results. They must not appear in the revised proposal.

The revised proposal must be fingerprinted again after these exclusions. The original 22-posting fingerprint and revised 20-posting fingerprint must be recorded side by side in the evidence. A change in posting membership must produce a different fingerprint.

## 3. Fingerprint rules

The fingerprint identifies the exact proposal being reviewed. It must not be reused for a changed proposal.

Generate a SHA-256 fingerprint from deterministic, compact JSON containing:

- Proposal scope
- Run ID
- Expiry timestamp
- Posting records sorted by board and then posting ID

Each posting record must contain these fields in this order:

1. `board`
2. `id`
3. `title`
4. `location`
5. `decision_score`

Serialize as UTF-8 JSON using compact separators with no extra whitespace, then calculate SHA-256 over the resulting UTF-8 bytes.

Record both values in the evidence:

| Proposal | Posting count | SHA-256 |
|---|---:|---|
| Original proposal | 22 | `d8294c13cb51ffbcbc3362191ca8d45d782dac9d1ab9fcb5f1e22b1cf4034d1a` |
| Revised proposal | 20 | `2e953ff762994bff35c1e6d18a0c6c65c5988353a59a6d5ecfc674884f1512f1` |

Do not approve the revised proposal until its fingerprint has been generated and checked. Any change to scope, run, expiry, posting membership, title, location, or decision score requires a new fingerprint.

## 4. Who can approve

I am the human accountable for the approval decision.

- The agent cannot approve its own recommendations.
- Claude or Claude Code cannot approve on my behalf.
- Alex Morgan is a fictional job-search persona, not the approver.
- Reviews and suggestions from other people do not count as approval unless I explicitly record the decision.

An approval must be recorded in `APPROVAL.json` with:

- Proposal fingerprint
- Approver identity
- Approval timestamp
- Expiry timestamp
- Verdict

The gate must validate the approval record against the current proposal. An approval is invalid if it has expired, the fingerprint changes, the memory version changes, or a posting is absent from the newest response from its board.

## 5. Allowed verdicts

The approval record supports four verdicts:

- **APPROVED:** I authorize eligible postings in this proposal to move into my personal application-tracking list for further human review and application preparation.
- **NO:** I reject the proposal or an individual posting. A rejected posting must be removed from the proposal. Any change to the proposal requires a new fingerprint.
- **NOT_YET:** Approval is blocked until a specified issue is resolved. This does not count as approval.
- **SOMEONE_ELSE:** The decision requires confirmation or action from another person or party. It is not approval.

Sponsorship requirements should be recorded at the individual-posting level. A posting requiring sponsorship confirmation can carry a `SOMEONE_ELSE` flag without blocking approval of every other posting in the proposal. That posting cannot move into application preparation until the required confirmation is obtained.

## 6. What APPROVED permits

APPROVED permits eligible postings to move into my personal application-tracking list for further human review and application preparation.

It does **not** authorize the agent or another tool to:

- Submit a job application.
- Contact a recruiter or employer.
- Send messages on my behalf.
- Make commitments or accept an offer.
- Represent that I have approved an application.

I will personally review and decide whether to apply to each job.

## 7. Proposal-level and posting-level checks

Approval must be evaluated at both levels.

**Proposal-level checks:**

- The proposal has a valid, unexpired fingerprint.
- The scope and run ID match the approval record.
- The memory version has not changed since approval.
- Required source-level liveness verification has succeeded.
- The human approval record is valid.

**Posting-level checks:**

- The posting is still present in the newest response from its board.
- The posting remains eligible under the current filter.
- The posting has not received an individual NO decision.
- Any required sponsorship confirmation is resolved before it moves into application preparation.

A proposal-level NOT_YET blocks the entire proposal. An individual NO removes only that posting, but the proposal must then be fingerprinted again.

## 8. Current liveness status

The December 9 run reported 18 gone Glean postings, but the liveness check returned `nothing_to_check` and zero requests.

The December 12 run reported 5 gone Glean postings, but its liveness check also returned `nothing_to_check` and zero requests.

Neither run successfully verified source-level availability. The absence of reported mismatches must not be treated as a successful liveness check.

The missing `evidence/js4/` directory and the referenced validation files in `agent/run_js4.py` must be investigated before treating liveness as verified.

Until the liveness issue is fixed and source-level checks succeed, the proposal remains **NOT_YET**.

## 9. Embarrassment and second-pass review

The second-pass review is documented in:

- `evidence/embarrassment_candidates.txt`
- `evidence/embarrassment_reasons.txt`

Of the 15 current embarrassment cases, 13 received REJECT and 2 received KEEP. The rejection reasons do not consistently demonstrate that the intended negative condition was detected. In particular, the internship examples were often rejected because their scores were below the threshold, rather than because the internship condition was identified.

S04 and S09 were false KEEP results and have been removed from this proposal. The 404 Glean posting is absent from the December 12 proposal and is not included in the current 15-case denominator.

The matching KEEP IDs across the December 9 and December 12 runs do not establish that the underlying titles, locations, or scores were unchanged.

## 10. Persona and sponsorship assumption

The current `data/persona_alex.json` does not contain a visa, sponsorship, work-authorization, or citizenship field.

For this JS5 approval exercise, I am explicitly adding the assumption that Alex Morgan requires employer sponsorship. This is a JS5 persona assumption, not a fact contained in the original persona file. The same assumption must be reflected in `REGISTER.md`.

Sponsorship must be checked for each employer and posting. Do not assume that every employer has the same sponsorship policy.

## 11. Attention budget

I will review no more than 25–30 postings in one sitting.

Postings should be sorted by:

1. Descending decision score.
2. Board name, alphabetically, as a tie-breaker.
3. Posting ID, alphabetically, as the final tie-breaker.

If more than 30 postings are pending, the remainder must wait for another review session. They must not be automatically approved. Any overflow proposal must have its own run ID, fingerprint, and expiry.

## 12. Final approval rule

The December 12 proposal is **NOT_YET** until:

1. S04 and S09 are excluded from the proposal.
2. The revised 20-posting fingerprint is generated and recorded.
3. The liveness issue is resolved and source-level verification succeeds.
4. I review the revised proposal and create a valid human approval record.

No approval should be inferred from a KEEP decision, a passing test suite, a matching fingerprint comparison, or the absence of liveness mismatches.

Only a valid, unexpired human approval record matching the exact revised proposal can authorize the next step.