# 10. Transfer reflection

Status: **draft, 2026-12-18; Aditya's 10.1, 10.2 and Memo B drafted 2026-12-20, pending his review.** Chapter 15 asks for the recommendation in separable parts. Memo A is
the machine's analysis; Memo B is the person's account and decision. Claude (Opus 5.5) wrote Memo
A below: an evidence assembly and a comparison of all four options, including doing less, against
the chapter's criteria. **It recommends nothing.** Memo B, the reflection sections and the decision
are Aditya's: his first-person draft text, placed by Claude on 2026-12-20, with evidence links Claude
added marked [Claude]. Links: [brief](brief.md) · [evidence](evidence.md) ·
[audit note](audit-note.md) · [artifact](artifact.md) · [CONTRIBUTIONS.md](../CONTRIBUTIONS.md).

**Controlled recovery cited (added 2026-12-20, R2-04).** The controlled failure and its reviewed
recovery are recorded as a casebook entry in [audit note 9.3a](audit-note.md). It draws on Aditya's
demonstration ([EVIDENCE.md](../runs/demo/controlled-failure-20261218/EVIDENCE.md)) and on its repeat
in the stranger run ([STRANGER-RUN.md](../STRANGER-RUN.md)). Memo A's "Benefit" row (C7) refers to it.

## 10.1 What I will hand to an agent more readily (Aditya)

*Aditya (DRAFT pending his review, 2026-12-20):* I would delegate implementation from a clearly defined
interface, repetitive test execution, dashboard development, documentation consistency checks and
structured evaluation reporting. DayThread showed me that AI coding agents are particularly useful
when I can define the expected behavior and verify the resulting state independently.

[Claude: evidence for each item]
- **Implementation from a clearly defined interface:** interface v0.5.1 (`d70f6c90`), then the core
  implemented against it with no signature change (`82769f49`). Aditya's acceptance tests
  (`c70c8019`) were committed first, and 19/19 pass.
- **Repetitive test execution:** the four suites re-run at each verification step (V-09, V-13, V-17,
  V-18, V-19), and the 122-test stranger run on a second Mac (V-16).
- **Dashboard development:** server `f35f137d` and dashboard `77a1474e`, plus later fixes found in
  the browser (V-10, V-14, V-18).
- **Documentation consistency checks:** the link audit from a fresh extraction (V-15) and the R2
  remediation (`d50035f6`, `fcebf4e5`, `480d845e`).
- **Structured evaluation reporting:** the frozen pipeline (`c1149c92`) and its single run's report
  (`25b6c787`).
- **Verifying the resulting state independently:** the audit trail and the database export of the
  demonstration (V-11), and the stranger run's audit trail (V-16).


Evidence Aditya may draw on (Claude's list of where the work happened, not a judgment):

- **Built by Claude against his tests:** the implementation, written against his acceptance
  tests. 19/19 passed, and his tests were committed (`c70c8019`) before any implementation.
- **Built by Claude:** the evaluation pipeline, the freeze and the dashboard.
- **Kept by Aditya, inside an agent workflow:** the held-out generation ran in an isolated agent
  session, and he reviewed every label (0 corrected).

## 10.2 What I will keep practising (Aditya)

*Aditya (DRAFT pending his review, 2026-12-20):* I want to continue practising requirements
definition, acceptance criteria design, evaluation methodology, failure analysis and deciding what
evidence is sufficient to support a claim. The difference between D4 and D6 reinforced why these
decisions require my attention. I also want to improve my ability to recognize when a technically
correct implementation fails to satisfy the original requirement.

[Claude: evidence]
- **Approval-gate decisions:** Aditya changed Claude's drafts. Expiry rejects at the deadline and
  records nothing; `decide` takes the exact request id (interface v0.4, CONTRIBUTIONS 2026-12-16);
  one decision per snapshot request (v0.5.1, `d70f6c90`).
- **Acceptance criteria and pass marks fixed before implementation:** D4 and D6 in
  [gates](gates.md); the tests `c70c8019`.
- **Evaluation methodology:** the predictions before any model (`6de72f37`); D-01 and D-02 before
  the run (`a0d225d0`); the freeze (`c1149c92`); the one held-out run (`25b6c787`). D4 passed and D6
  failed (16/20 reached review against 17 required), and the post-hoc reading is `dbb4601b`.
- **Deciding what evidence is sufficient:** his PM-5 hand comparison (`744a68ae`), where an exact
  quote passed verification beside an unjustified interpretation, and his R2 judgments
  ([audit note](audit-note.md) 9.2).
- **A technically correct implementation that fails the requirement:** the unroutable flags HO-013
  and HO-025 (audit note 9.3), and the unmet Day 2 criterion (evidence C14).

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

**DRAFT pending Aditya's review (2026-12-20).** Aditya's first-person reasoning, placed by Claude.
Evidence references marked [Claude] were added from the record.

| Part | Aditya |
|---|---|
| What Claude produced (pointing to Memo A and the record) | Claude implemented substantial portions of the application, training and evaluation pipelines, dashboard, automated checks and documentation. Memo A organizes the evidence and compares the four possible decisions. [Claude: [SOURCES.md](../SOURCES.md), "What Claude contributed"; Memo A in 10.3.] |
| What I add that the packet could not show | My priority is whether a genuine concern reaches the person responsible for reviewing it. From my perspective, a missed concern carries greater consequences than an additional review request, although excessive false alarms also create unnecessary workload. |
| Why the evidence should be trusted (graph rows in [evidence](evidence.md), not Claude's confidence) | The predictions and acceptance criteria were recorded before implementation and evaluation. The model and evaluation configuration were frozen before the single held-out run. The controlled failure, audit trail and stranger run provide additional evidence. The limits: the held-out set is small (40 rows), the held-out and training sentences come from the same model family, and there is no clinical validation. [Claude: graph rows C4, C5 and C7 (gate, executor, controlled failure); C8 and C9 (held-out D4 and D6); C12 (isolation, self-reported); C13 (stranger run); and C14 (the unmet Day 2 criterion).] |
| Why this is the right action here, for these people | The project demonstrates how raw conversational evidence, a fine-tuned classifier and human approval can work together. However, a real care coordinator should not have to depend on a system that can identify a concern and still fail to place it in the review queue. |
| **Decision: ship / narrow / defer / stop**, with reasons | **NARROW.** I would retain DayThread as a supervised educational prototype using synthetic conversations, local processing and simulated actions. I would restrict its use to demonstrations and further evaluation. I would not authorize real client data, clinical decisions or external follow-up actions. The model passed D4 with an F2 of 0.891, compared with 0.510 for the keyword baseline. The complete workflow failed D6 because only 16 of 20 positive cases reached review, one short of the 17 required. |
| Rejected alternatives, and why | **SHIP:** the unresolved routing failure and limited evaluation evidence make broader use premature. **DEFER:** postponing the entire prototype would unnecessarily discard its demonstrated educational value. **STOP:** the controlled-failure recovery and approval mechanisms demonstrate enough value to justify continued experimentation. |
| Conditions, owner, review date, what would change the decision, who may revisit it | **Owner (proposed):** Aditya Raj. **Review date (proposed):** 2027-01-20, or before any expansion of scope, whichever occurs first. **Before reconsidering broader use, I would require:** a fallback review path for unclassified model flags; fresh, independently authored evaluation data; successful D4 and D6 results on that new evaluation; additional shortcut-learning and semantic-drift checks; evidence for any claimed cross-day memory functionality; and qualified domain review and appropriate consent before considering real-world use. **What would trigger an earlier review:** any evidence of additional missed concerns, unacceptable review workload or privacy issues. The current evidence does not establish that DayThread is safe or effective for real-world care delivery. |
