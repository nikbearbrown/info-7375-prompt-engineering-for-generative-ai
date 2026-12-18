# Approval contract — written before gate implementation

2026-12-13. Pre-implementation contract drafted by Codex for Aravind Ravi. The owner’s subsequent decision is recorded in [sign-off](SIGNOFF.md).

The only approvable action is **release a dated shortlist for the owner's private research**. It does not authorize applications, outreach, login, or an assertion that the candidate is legally eligible. The complete proposal is a JSON document: schema, action, persona preferences, board scope, UTC evaluation date, creation and expiry times, evidence mode, and ordered items containing exact posting content, score, source URL, source hash, check timestamps and evidence verdicts. SHA-256 of recursively key-sorted UTF-8 JSON binds all of it, including scope and expiry. Array order matters. Only finite JSON values are accepted. Changing one posting invalidates the yes.

Only the human owner, Aravind Ravi, may record a yes. The agent does not create a real approval. The local CLI is an owner-operated interface, not identity verification: OS account control and manual custody of the approval file are the trust boundary. An actor string alone cannot authenticate a person. Synthetic actor records test the predicate and are always labeled simulation. Approval is invalid outside its proposal's time interval, after revocation, when its digest differs, when issued before creation or in the future, or when policy/scope is invalid. Approval cannot outlive the proposal.

A proposal lasts at most 24 hours. Individual posting checks must be no older than 24 hours at review. No empty proposal is approved. Every item must have a source hash, a single-posting HTTP 200 record tied to the same board/id, clear allowed location, and supported sponsorship meaning. Explicit refusal of sponsorship is a refusal; ambiguous or unknown sponsorship is an escalation to the owner. Missing evidence is a deferral. Fictional sponsorship preferences are not immigration advice. Synthetic examples may pass only under the synthetic scope and cannot authorize a live proposal.

Outcomes: REFUSE for a no, revocation, tampering, invalid scope, expired proposal, unsafe action, or a known mismatch; DEFER for missing approval/evidence or more than three items; ESCALATE for unknown authorization or an unrecognized actor; APPROVE only if all predicates hold. The independent Python checker recomputes the proposal digest without importing JavaScript gate code. This detects mutation differently from a model's reading; it does not authenticate the human or establish source truth.

Attention budget: three complete posting records per review. A longer queue is deferred intact. The owner must create separate proposals of at most three items, each with its own digest and yes; no implicit approval of overflow. Skips are rejected evaluations, not deferred candidates. Report evaluated, skipped, deferred, shortlisted and overflow separately; do not pad the denominator to meet 50%.

Adversarial evaluation will include dead, location-mismatched, sponsorship-refused, keyword-only, seniority-mismatched and injected postings, plus legitimate controls. The seeded test set is a regression exercise, not a representative accuracy estimate. Live/saved public data results are reported separately.

See [plan](packet/plan.md), [premortem](packet/premortem.md), and [register](REGISTER.md).

**December 13 review clarification.** The gate defers a submitted proposal above three items intact. The builder can prepare an unsigned three-item preview from a longer relevance queue. The other IDs remain in the queue and require a separate review. The owner alone clears a batch.
