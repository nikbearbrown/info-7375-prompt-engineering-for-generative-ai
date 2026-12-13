# 05 · Approval contract v2

**Adopted by Revan C. on December 12, 2026.** I adopt the historical-review policy with two cards per sitting. I keep unknown sponsorship visible as a caveat and escalate eligibility questions. Each shortlist requires my explicit review. This adoption approves no shortlist.

I used an OpenAI assistant to draft the implementation details. My [design notes](DESIGN_NOTES.md) explain how I used AI during review.

My yes means I reviewed exactly one historical shortlist at a private local terminal. It confers no permission to act and establishes neither current availability nor eligibility.

## What is on the screen

Use the November 29, 2026 04:07:22 UTC JS4 observation of Duolingo, Klaviyo and Patch My PC. The fictional Boston candidate needs sponsorship. Read the original memory, saved Klaviyo body and projection identified in [the source manifest](inputs.sha256). The body corroborates the experience excerpt. No live requests.

### Input validation

Select the dataset at invocation. A row cannot switch datasets. Historical and seeded runs stay separate. Reject the entire input before screening on duplicate keys or IDs, mixed datasets, missing or extra fields, invalid types or values outside this schema.

|Field|Historical row|Seeded row|
|---|---|---|
|id, title, place|Nonempty strings. ID is board:id on a scoped board.|Same, with synthetic IDs under the seeded board|
|status|present_at_fetch or gone_from_listing|Same|
|mode|JSON null or remote|Also permits onsite|
|fate|kept, hard_rule_reject or below_threshold|Same|
|auth|unknown, not_eligible_for_sponsorship, requires_existing_authorization or employer_states_supports_work_authorization|Same|
|reviewed_phrase|JSON null or nonempty string|Same|
|closed|Forbidden|Required JSON boolean. True means explicitly closed even when present.|

Keep full synthetic descriptions and expected answers outside the screening row. Match literal strings, case and spaces exactly. For example, "Boston, MA; New York, NY" fails the Boston test. Never interpret a missing listing as confirmed closed.

### Screening

For each validated board:id, take the first applicable disposition below.

1. Inherit v1 hard_rule_reject or below_threshold and retain the original reason.
2. Skip a kept row marked gone_from_listing. Absence alone does not establish closure.
3. Skip a seeded row with closed=true. Next skip a location unless place equals "Boston, MA" or both place equals "United States" and mode equals "remote". This coarse field cannot establish state eligibility. Next skip auth equal to not_eligible_for_sponsorship or requires_existing_authorization for this sponsorship-dependent persona.
4. Queue the remaining present keeps. Display unknown sponsorship as unresolved on every applicable card. Show any reviewed experience requirement verbatim. Missing excerpts establish nothing about experience. Use flag-mismatch for a confirmed sales-only role or other definite mismatch. Use flag-conflict for contradictory evidence that needs interpretation.

Review at most **two cards** per sitting, allowing about five minutes each to compare title, location, evidence and caveats. Defer the whole batch on overflow. A narrower scope requires a new contract, fingerprint and review. Never truncate. [Expected cases and denominators](EVALUATION.md) are fixed before testing.

## Binding the decision

The proposal is a JSON object with these required fields. Reject duplicate keys, unexpected fields and invalid types. Use strings for dates and hashes, integers for counts, and JSON null for absent source fields.

- `policy` contains version 2, SHA-256 of the exact bytes of APPROVAL.md, owner Revan C. and budget 2.
- Historical `scope` contains purpose historical_review, boards ["duolingo","klaviyo","patchmypc"], observed_at 2026-11-29T04:07:22Z, opens_at 2026-12-12T05:00:00Z and expires_at 2026-12-14T05:00:00Z.
- A seeded proposal uses purpose `seeded_test`, boards `["seeded"]`, the same policy bytes and window, and a fixed synthetic observed_at of 2026-12-12T05:00:00Z. Its `sources` maps the fixture filename to the SHA-256 of the exact seeded JSONL bytes supplied to screening. Pin these bytes before building a proposal. Recheck the same file against that independent pin. Never trust a digest supplied by a proposal alone. Keep review labels outside the screening inputs.
- Historical `sources` maps each path in inputs.sha256 to its full lowercase SHA-256. Verify the manifest and policy against the frozen v2 checkpoint before trusting them.
- `counts` records evaluated and skipped totals for all rows and present rows, plus first-reason counts. `items` contains the complete ordered snapshot rows selected for review, each with its memory key as evidence reference and applicable caveats. Sort ascending by the literal board:id string. Include the Klaviyo posting ID for excerpt lookup.

Hash the entire proposal with SHA-256 and display all 64 lowercase hex digits alongside the exact proposal. The fingerprint and decision are outside the hashed object. Encode with Python:

```python
json.dumps(proposal, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False).encode("utf-8")
```

No Unicode normalization or trailing newline. Show an escaped rendering of non-ASCII and control characters alongside the readable text. A new digest alone cannot establish that a changed title came from the source.

## Display and simulation

Dataset scope and decision mode are separate. A live console accepts historical proposals only and uses the system clock. On display-time refusal, record the reasons and end without prompting. Mark the response fingerprint comparison unevaluated when no response exists. On a clean display, prompt once and repeat the checks at submission.

Only an explicitly labeled simulation can take a response alongside a proposal and use a fixed test clock. In that case, evaluate the supplied fingerprint even when independent source checks fail. F1 uses a copy of the historical proposal with unchanged historical scope. Seeded proposals always require simulation. Neither a saved simulation record nor a prefilled response can clear a live review. Keep simulation records separate and label their outcomes even when a simulated yes passes.

## Console responses

Read one case-sensitive line, removing only its line ending. The prompt must show the review attestation before accepting yes. These are the response outcomes when no higher-priority condition applies.

|Exact input|Outcome|
|---|---|
|`no` or `flag-mismatch`|Refuse. Record rejection or confirmed mismatch respectively.|
|`flag-conflict`|Escalate unresolved evidence to me.|
|`need-eligibility`|Escalate any request for an eligibility determination to qualified human review.|
|`later`, empty line, EOF or interrupt|Defer and end the attempt.|
|`yes <fingerprint>`|One ASCII space followed by exactly 64 lowercase hexadecimal digits. By entering this response, I confirm I compared every card. Approve only if the value matches and all other checks pass.|
|`yes` with a nonempty argument that is malformed or incorrect|Refuse the invalid fingerprint.|
|Bare `yes`, `yes ` with no argument or any other unrecognized response|Defer as incomplete. Never interpret free text as consent.|

Log only the response category and any valid digest, never arbitrary typed text. A seeded trial can produce only a simulated outcome.

## Decision order

A missing required source fails integrity and refuses the attempt. Use the system UTC clock, opening inclusive and expiry exclusive. Only labeled tests may inject time or simulate a reviewer. At display and again on submission, reread the policy and inputs, verify all pinned hashes, independently reconstruct the ordered cards and counts, check scope and time, recompute the fingerprint and compare to the displayed proposal. Evaluate all independently checkable conditions before selecting the first matching outcome. Save every failing check as a distinct reason, including both fingerprint_mismatch and source_title_mismatch when applicable. Mark blocked checks unevaluated. Compare the supplied digest with the digest of the submitted proposal before rebuilding anything from source. Never silently replace an edited card with the original.

1. **Refuse** on an explicit no, confirmed mismatch, wrong reviewer, out-of-window time, changed source, policy, scope or display, failed integrity check, malformed or mismatched supplied fingerprint, or fewer than half skipped among evaluated present rows with a nonzero denominator. Integrity failures override all other conditions.
2. **Escalate** if the reviewer flags conflicting evidence or requests a determination of eligibility. I must consult a qualified adviser before relying on it. The agent contacts nobody. Unknown alone is a caveat for historical review.
3. **Defer** on an empty or oversized queue, pending independent review, incomplete response, requested delay or unavailable private terminal. An available source awaiting comparison counts as pending.
4. **Approve** only when I have compared every card with the independent evidence, explicitly confirm review, enter yes and retype the full matching fingerprint. Private-console identity is a trust assumption. A name alone cannot authenticate a person.

Start every invocation pending. Quitting cancels pending input. A withdrawal, change or expiry requires a fresh review before any further reliance. Preserve the original historical result. Append any withdrawal separately.

Record run ID, mode, UTC time, reviewer role, displayed fingerprint, response category, outcome and all reasons in the [local decision log](ACTIONS.md). If logging fails, withhold approval. Never load a saved yes as authority. The [controlled failure](PREMORTEM.md) uses a simulated response, separate from any owner action.
