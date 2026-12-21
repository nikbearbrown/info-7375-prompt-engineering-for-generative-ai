# gates

*Compiled by Claude on 2026-12-20. Every decision listed is Siddi's, linked to where it is recorded verbatim.*

## The signed gate (D4)

Siddi, D4: "I want to use a digital signature with a passphrase-protected private key that only I control. My
approval should be tied to the exact proposal, run ID, decision, and timestamp. Any changes or expiration should
invalidate it." ([D4](../DECISIONS.md "expects: ### D4 · Approval check"))

**What the approver sees, and what the signature binds**
- `python -m js5 show <run>` prints the shortlist and each posting's evidence. Since review finding 3 it also prints
  every earlier signed decision on a returning posting and what changed since.
- `sign` prints those earlier decisions again before it asks for the passphrase.
- The signature covers the decision, the run ID, the creation time, the kind (real or seeded), the time it was signed
  and the note. It also covers a fingerprint of the 17 fields per shortlisted posting that `show` displays: title,
  location, URL, both verdicts, scores, sources, liveness and its time and reason, the text hash, role, status and
  reason ([js5/gate.py](../js5/gate.py "expects: FINGERPRINT_FIELDS")).
- Change any of them, or let 24 hours pass, and the approval no longer counts.
- Release also rechecks the boards and compares the posting text with the approved text.

**Where it falls short**
- Before 2026-12-20, 8 fields were signed. The URL and 8 other displayed fields were not (review finding 2, fixed)
  ([audit-note.md](audit-note.md "expects: Historical fingerprints: what changed")).
- Until 2026-12-20, an ssh-agent holding the key let a signature be made with no passphrase typed (review finding
  10b). Fixed after D24: signing reaches no agent.

## The decisions Siddi made at the gate

| When (ET) | Decision | What Siddi saw first | Record |
|---|---|---|---|
| 2026-12-19 22:30–22:44 | Reviewed the supervised run's proposal, then **refused** it | the review sheet of every posting and its evidence, and the proposed posting in detail (D15) | [review sheet](../evidence/supervised-run/2026-12-20T02-52-00Z-review.md "expects: everything the gate decided, with its evidence"), [detail](../evidence/supervised-run/stripe-8379544-detail.md "expects: Technical Operations Engineer, Revenue"), [D16](../DECISIONS.md "expects: refuse the supervised run's proposal") |
| 2026-12-19 22:59 (03:59:31Z) | the **signed** refusal, from Siddi's own PowerShell | the `sign` command's summary of run, fingerprint and time | [approvals.jsonl](../evidence/approvals/approvals.jsonl "expects: Although both judges classified the posting as relevant") |
| 2026-12-19 23:15 | **approve** the seeded R1, "for the controlled failure experiment only" | the seeded proposal and its label | [D18](../DECISIONS.md "expects: approve the seeded R1, for the controlled failure only") |
| 2026-12-19 23:42 | **approve** the seeded R3b, for the recovery only | R3a (the real judgment) and R3b (seeded) | [D19](../DECISIONS.md "expects: recovery: approve the seeded R3b, for the controlled failure only") |

No real proposal has been approved, so no real shortlist has been released.

## Deferral in the code, against Siddi's D25 §5 and D26

How `js5/gate.py` `classify` decides, in order ([js5/gate.py](../js5/gate.py "expects: def classify")):
1. confirmed gone: refuse;
2. missing title or location: **defer** until it is available (since D26; JS5 refused);
3. both judges say no: refuse;
4. work-authorization or legal wording: escalate;
5. liveness not confirmed: defer;
6. a verdict missing: defer;
7. both judges yes: propose;
8. judges disagree: Siddi's rule, defer.

Claude noted four differences between D25 §5 and this code. Siddi decided each one in D26 ([DECISIONS.md D26](../DECISIONS.md "expects: ## D26 · 2026-12-20, 08:52 ET"), item 1, pasted,
verbatim):

> * Missing title or location: I prefer deferral because incomplete information doesn't necessarily make a posting unsuitable. It should be reconsidered when the missing information becomes available.
> * Unknown liveness with both judges rejecting: I agree with refusing the posting because both judges have independently determined that it doesn't match Jordan's profile. Confirming liveness wouldn't resolve the relevance issue.
> * Work authorization or legal wording: I want to retain the existing escalation policy. These decisions require human judgment and fall outside the agent's authority.
> * Missing history: I'm comfortable with the wording "not recorded." It accurately communicates that historical evidence is missing.

- **Done:** the first is implemented test-first (`tests/test_d26_missing_fields_deferred.py`, evidence 64 and 65).
  The other three keep the code as it was, and the same test file guards them.
- **Placement:** the missing-field check comes after "confirmed gone", so a closed posting is still refused when a
  field is missing too. Claude chose this placement; Siddi confirmed it and gave the reasons
  ([DECISIONS.md D33](../DECISIONS.md "expects: ## D33 · 2026-12-20, 20:54 ET"), 20:54 ET, verbatim):

  > I confirm the current placement of the missing-title/location check at step 2 of 8.
  >
  > A posting confirmed as gone should always be refused, regardless of missing information. For live or unconfirmed postings, I prefer deferral when essential information is missing because an incomplete posting could lead to an inaccurate judgment.
  >
  > I understand that this takes precedence over disagreements, matching rejection decisions and work-authorization wording. Any applicable escalation requirements should still be evaluated when the missing information becomes available.
  >
  > Please retain the existing order and document my reasoning. No implementation changes are necessary.

## Other gates Siddi held

- **The labels:** Siddi labelled all 20 evaluation postings before implementation (D9, D10)
  ([eval/README.md](../eval/README.md "expects: ## Labels")).
- **Approval to implement:** "once both evaluation sets are labelled, frozen and committed" (D10).
- **The held-out run:** approved once, after recording the exact implementation (D13); no second run (D14).
- **Each change after the review:** approved finding by finding, in priority order (D22, D23).

Next: [premortem.md](premortem.md "expects: # premortem").
