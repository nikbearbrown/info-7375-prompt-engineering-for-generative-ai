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

## Deferral in the code, against Siddi's D25 §5

How `js5/gate.py` `classify` decides, in order ([js5/gate.py](../js5/gate.py "expects: def classify")):
1. missing title or location: refuse;
2. confirmed gone: refuse;
3. both judges say no: refuse;
4. work-authorization or legal wording: escalate;
5. liveness not confirmed: defer;
6. a verdict missing: defer;
7. both judges yes: propose;
8. judges disagree: Siddi's rule, defer.

Matches D25 §5:
- unknown liveness, a split verdict or a missing verdict defers;
- a new check time alone is not new evidence;
- a field an earlier run never recorded is shown as "not recorded";
- a posting deferred only for the review budget comes back next run;
- confirmed gone is refused;
- an eligible posting needs a fresh approval under the new fingerprint.

Differs, noted by Claude on 2026-12-20 for Siddi to decide, and not changed:
- a posting missing its title or location is refused, not deferred (JS5 APPROVAL.md §4a);
- a posting with unknown liveness that both judges reject is refused, not deferred;
- work-authorization or legal wording is escalated, a JS5 rule (REGISTER.md §5) that D25 §5 does not mention;
- the display says "not recorded" where D25 says "unavailable".

## Other gates Siddi held

- **The labels:** Siddi labelled all 20 evaluation postings before implementation (D9, D10)
  ([eval/README.md](../eval/README.md "expects: ## Labels")).
- **Approval to implement:** "once both evaluation sets are labelled, frozen and committed" (D10).
- **The held-out run:** approved once, after recording the exact implementation (D13); no second run (D14).
- **Each change after the review:** approved finding by finding, in priority order (D22, D23).

Next: [premortem.md](premortem.md "expects: # premortem").
