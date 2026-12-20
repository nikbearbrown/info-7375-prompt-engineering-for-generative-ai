# 10. Transfer reflection

Status: **draft, 2026-12-18.** Chapter 15 asks for the recommendation in separable parts. Memo A is
the machine's analysis; Memo B is the person's account and decision. Claude (Opus 5.5) wrote Memo
A below: an evidence assembly and a comparison of all four options, including doing less, against
the chapter's criteria. **It recommends nothing.** Memo B, the reflection sections and the decision
are Aditya's and are left blank. Links: [brief](brief.md) · [evidence](evidence.md) ·
[audit note](audit-note.md) · [artifact](artifact.md) · [CONTRIBUTIONS.md](../CONTRIBUTIONS.md).

**Controlled recovery cited (added 2026-12-20, R2-04).** The controlled failure and its reviewed
recovery are recorded as a casebook entry in [audit note 9.3a](audit-note.md). It draws on Aditya's
demonstration ([EVIDENCE.md](../runs/demo/controlled-failure-20261218/EVIDENCE.md)) and on its repeat
in the stranger run ([STRANGER-RUN.md](../STRANGER-RUN.md)). Memo A's "Benefit" row (C7) refers to it.

## 10.1 What I will hand to an agent more readily (Aditya)

*Aditya:* (Chapter 15: point each item to project evidence: a transcript line, a diff or a commit.)

Evidence Aditya may draw on (Claude's list of where the work happened, not a judgment):

- **Built by Claude against his tests:** the implementation, written against his acceptance
  tests. 19/19 passed, and his tests were committed (`c70c8019`) before any implementation.
- **Built by Claude:** the evaluation pipeline, the freeze and the dashboard.
- **Kept by Aditya, inside an agent workflow:** the held-out generation ran in an isolated agent
  session, and he reviewed every label (0 corrected).

## 10.2 What I will keep practising (Aditya)

*Aditya:*

Evidence Aditya may draw on:

- **His decisions that changed Claude's drafts:**
  - expiry: reject at the deadline, record nothing;
  - the exact request id;
  - one decision per snapshot request.
- **His own artifacts:** the predictions, P-01 to P-03, written before any model existed, and the
  coordinator role in the demonstration.

## 10.3 Memo A: the options against the same criteria (Claude's draft)

**Criteria:** Chapter 15's list, applied unweighted. The weights are Aditya's to choose.

**The use being judged:** the bounded use in the [brief](brief.md), a local, synthetic, simulated
check-in assistant with a human gate. Not a real care deployment.

| Criterion | Evidence | Ship (as is, for the brief's bounded use) | Narrow | Defer | Stop |
|---|---|---|---|---|---|
| Benefit | the raw-sentence check caught the omission the summary lost (C7); held-out D4 passed (C8) | keeps every demonstrated part | keeps the gate and the record, and changes the routing so that every model flag reaches review (see the candidate below) | none until the condition is met | the October and December lessons remain as records |
| Data exposure | synthetic only; nothing leaves the machine (C11) | no change | no change | no change | none |
| Action consequence | one simulated, internal receipt after a bound approval (C5) | no real effect | same | same | none |
| Evidence strength | D4 passed with no FPR margin; D6 failed (16/20); same model family; n = 40 | the D6 fail is unresolved | a routing change would need a **new** held-out set to show its effect, because this one is spent | waits for a human-written held-out set | — |
| Reversibility | local; delete the folder | fully reversible | fully reversible | — | — |
| Review labour | every flag costs a coordinator decision; held-out false alerts that reached review: 2 of 20 negatives | as measured | more items, because the unroutable flags would be added | — | — |
| Consent | fictional client; no real people | in scope only as a demonstration | same | real use would need consent that does not exist | — |
| Maintenance | pinned dependencies; any retraining needs a new held-out set | as documented | adds one change and one evaluation | — | — |
| Unresolved harm | a silent `needs_review` that never reaches the coordinator is a hidden miss (HO-013, HO-025) | stays | addressed by design, not yet shown by evaluation | — | — |

**Candidate change for "narrow"** (not implemented; it would change a frozen component):
- **The change:** when the model flags a sentence, no rule fires and the router finds no concern
  type, create a review item with concern type `unspecified` instead of leaving the sentence
  `needs_review` without one.
- **Effect on this held-out run, if applied after the fact:** HO-013 and HO-025 would have
  reached review. The cost is the extra review items on negatives that are flagged but
  unroutable; none of the 20 held-out negatives was in that state.
- **Status:** this is a post-hoc reading. It is not evidence, and it would need a fresh held-out
  set.

**Sensitivity questions** (Chapter 15) that could change the choice:
- Would the decision change if the router change were made and re-evaluated?
- Would it change if the held-out FPR had been 4/20?
- Would it change if a person, not Claude, had written the held-out set?

**Restraint:** this packet does not establish that DayThread would help or be safe with real
clients, or that its checker generalises beyond Claude-written sentences.

## 10.4 Memo B: my account and decision (Aditya)

| Part | Aditya |
|---|---|
| What Claude produced (pointing to Memo A and the record) | |
| What I add that the packet could not show | |
| Why the evidence should be trusted (graph rows in [evidence](evidence.md), not Claude's confidence) | |
| Why this is the right action here, for these people | |
| **Decision: ship / narrow / defer / stop**, with reasons | |
| Rejected alternatives, and why | |
| Conditions, owner, review date, what would change the decision, who may revisit it | |
