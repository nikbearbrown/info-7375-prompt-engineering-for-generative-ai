# Audit note — WorthLoop

**Date:** 2026-12-18

[Artifact](artifact.md) → Audit note → [Transfer reflection](transfer-reflection.md)

## Predictions before the document critique

FINAL-CP72 (c30287bf) committed the three document-audit predictions
before the review of this packet. Their original wording and
confidence levels are in [PREDICTIONS.md](../PREDICTIONS.md):

- Evidence and links (75%): at least one missing, outdated or
  insufficient reference.
- Strength of claims (65%): at least one conclusion stronger
  than the evidence.
- Human authority (85%): no contradiction about who approves,
  releases or submits an application.

These predictions do not retroactively cover the earlier
Frictional audit or stranger run.

## Earlier review findings and already recorded rulings

[Frictional baseline](../review/frictional_baseline_2026-12-11.md)
inspected JS5. The [second report](../review/frictional_run2_2026-12-18.md)
inspected a fresh local clone at CP70, not this packet draft.
The detailed findings, the student's rulings and next checks
are preserved in [FRICTIONAL-RESPONSES.md](../FRICTIONAL-RESPONSES.md).

| Finding | Recorded ruling and evidence |
|---|---|
| Missing recognized dated entries and installation instructions | Verified fixes; second audit recognized six entries and all seven README headings |
| Missing prediction results | Reasoned disagreement with parser's count; actual missing test-count result subsequently recorded in CP71 |
| Missing root LICENSE | Genuine standalone gap; still unresolved, given the decision not to add a separate license |
| Unmatched commit | Reasoned disagreement: Frictional's own commit is from another repository; other strings can be non-commit hashes |
| Missing dependency manifest and dated script naming | Reasoned disagreement, stdlib-only toolchain and deliberately dated evidence scripts |
| Five of six days of log coverage | Follow-up entries added in CP71; next audit still needed to validate recognition |
| Missing verification/contribution documents; no container run | Genuine open items at time of second audit; do not infer execution from static inspection |

Peer observation is separate from static review. The stranger run
completed without assistance, according to the session account,
and the peer identified the planted false claim. The standalone
verifier skipped two corpus-dependent checks. See
[STRANGER-RUN.md](../STRANGER-RUN.md) and
[peer answers](../review/peer_answers_2026-12-18.txt).

## Final document critique — 2026-12-18

The document review followed the three predictions committed
in FINAL-CP72 (c30287bf). It examined all ten packet documents,
their links, and their consistency with the existing project
records and implementation.

This was an AI-assisted review of the packet drafts, not an
independent human audit. All 124 relative links resolved in
the full repository.

### Findings and my rulings

| Finding | My ruling | Action |
|---|---|---|
| README still describes nine packet documents as unwritten | Genuine | Update the README and rubric map to reflect the completed packet. |
| README says the agent runs on a schedule | Genuine | Correct the description to say that the agent runs when started by an operator, as stated in REGISTER.md §2. |
| The record predicate in gates.md describes later non-counting decisions too broadly | Genuine | Correct the condition to require a valid approved line with no later matching withdrawal, consistent with tools/gate.py. |
| The premortem promised an aggregate count of struck claims with its denominator, but no corresponding result was found | Genuine, unresolved | Preserve the original prediction and acknowledge the missing measurement. |
| Human approval authority is consistent across the packet | No issue found | Retain the separation between agent actions, human approval and local handoff. |

I accept the four genuine findings. Although all relative
links resolve, not every statement was fully supported or
up to date. This distinction matters because a working link
does not establish that its accompanying claim is correct.

## Failed and limiting cases to consider

- The planted claim passed mechanical checks, requiring a separate
  human reading. See [controlled failure evidence](evidence.md).
- Both evaluation arms missed the only initially labeled fit.
  After recheck the held-out pool contained no fits.
- The real Stripe packet expired and was refused, rather than
  approved and handed off.
- A stale writer's state write failed. It ended incomplete without
  creating its own proposal or appending notes.
- The first build's Python 3.11 failure contradicts the original
  all-builds-pass prediction; Build 6 later passed.
- The peer's successful standalone run was partial verification,
  not an independent reconstruction of the missing corpus.

## Gap Account

The different reviews answered different questions, and none
of them established that WorthLoop is reliable in every
situation.

Frictional identified structural and documentation issues,
but it did not execute the system or determine whether a
claim was a fair interpretation of a persona field.

The automated tests verified specific behaviors under
defined conditions. They could not establish that the
system would identify suitable jobs across a representative
population of postings.

The stranger run demonstrated that another person could
follow my instructions and identify a deliberately false
claim. However, one successful session does not establish
that every reviewer would notice a misleading claim.

The document audit checked consistency, references and
the strength of claims. It could not independently verify
every historical interaction or replace the original
execution evidence.

Finally, the held-out evaluation contained no suitable
postings after the label recheck. This limits what I can
conclude about the system's ability to identify suitable
jobs.

These gaps prevent me from treating WorthLoop as a
production-ready application agent. Further evaluation
and independent human review would be necessary before
expanding its scope.

The [transfer reflection](transfer-reflection.md) records the
student's decision after reviewing those limits.
