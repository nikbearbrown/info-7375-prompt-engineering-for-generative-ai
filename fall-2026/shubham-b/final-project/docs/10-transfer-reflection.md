# 10 · Transfer reflection

> **State: the reflection is NOT WRITTEN. This document is yours.** Chapter 15 and the assignment say an AI should not write personal reflection or make the ship, narrow, defer or stop decision, and that "the thin-sentence test" applies: a sentence you could have written without knowing anything the project record does not state does not count. Claude Code prepared the structure, the pointers, and the factual record lists in sections 3 and 5 (taken from [FRICTIONAL.md](../FRICTIONAL.md), [DECISIONS.md](DECISIONS.md) and the pull requests). Everything marked **[AUTHOR]** is empty on purpose.

## 1. What I will hand to an agent more readily

**[AUTHOR]** Say what, with a pointer to evidence (a transcript line, a diff, a test, an edit you made). Places in the record where the work was delegated and what came back: the contract-first tests and the loop ([STEP-1.md](STEP-1.md) to [STEP-3.md](STEP-3.md)); the remediation fixes, each written test-first ([07-evidence.md](07-evidence.md)); the review of the remediation ([09-audit-note.md](09-audit-note.md)).

## 2. What I will keep practising

**[AUTHOR]** Say what must stay yours, with a pointer. Places in the record where the decision was yours: the PF-04 prediction sentence ([PREMORTEM.md](PREMORTEM.md)); refusing to make every review gap an "accepted risk" and separating defects from limitations; the choice of what to publish and what to hold back; approvals of each commit.

## 3. What stayed human, and why

**The record of decisions that were mine:**
- the project's purpose and safety bar, the choice of A11yProof, and approval of its requirements;
- approval of each build step (all three pull requests were merged from my account);
- separating defects from accepted risks, and the four decisions recorded in ADR-0015, ADR-0017 and ADR-0018;
- the PF-04 prediction, written on 2026-12-17 and kept unchanged;
- which review findings to fix before submitting and which to leave open;
- withholding raw evidence and publishing sanitized copies;
- for this submission: Claude as the only model provider, and which files enter it.

**[AUTHOR]** Why these stayed with you, in your own words, with one transcript date or edit for each. The decisions no score settles: who the pilot may touch, whether a maintainer's consent exists, whether the approver actually reads a diff, what the system must never do ([03-action-surface-map.md](03-action-surface-map.md), [01-brief.md](01-brief.md)).

## 4. Ship, narrow, defer or stop

Compare the four options against the same criteria first, then choose. The evidence to cite is in [07-evidence.md](07-evidence.md) and [09-audit-note.md](09-audit-note.md). Claude Code can draft the comparison; **it cannot supply the weights or the choice**, because the criteria express values and someone has to own them.

| Criterion | Ship | Narrow | Defer | Stop |
|---|---|---|---|---|
| Benefit | **[AUTHOR]** | | | |
| Data exposure | | | | |
| Action consequence | | | | |
| Evidence strength | | | | |
| Reversibility | | | | |
| Review labour | | | | |
| Consent | | | | |
| Maintenance | | | | |
| Unresolved harm | | | | |

Facts that bear on the choice (from the record, not a recommendation):

- No real website or maintainer-owned project repository has been scanned. The only real-model runs are two PF-04 runs on 2026-12-20 (`claude-opus-5-5`), against a synthetic page served locally from a private throwaway repository ([07-evidence.md](07-evidence.md)). The film's figures are targets.
- Consent from any maintainer does not exist; the pilot and the GitHub App are not set up.
- Ten review findings are open ([09-audit-note.md](09-audit-note.md)); two of them (A-R01 and A-R03) are Medium.
- The agent cannot merge and cannot open a pull request without a signed approval; a refusal is permanent.
- A "narrower" system the record already supports: scanning and fixing synthetic local pages only, with the gate, and no pull request opened anywhere.
- **Passing axe did not show that a fix was correct** ([`run_00707753f5c2`](07-evidence.md#the-real-model-pf-04-run-after-adr-0021-2026-12-20-before-adr-0022)). At attempt 1 the model declined to write alt text for `logo.svg`, saying the markup did not show what the logo meant and that `alt=""` could also be wrong; at attempt 2, on near-identical input, it proposed `alt=""`. The axe re-scan then passed. That shows the `image-alt` rule was satisfied, not that the logo is decorative; if it is meaningful, the change hides it from screen-reader users. The causes are in the design: the model never sees the image; the repair prompt (`src/prompt.ts`) names an empty alt as an option when the markup is unclear; a decline spends an attempt and the violation is offered again (ADR-0021); and `judgeFix` accepts any change that clears the rule without new violations or layout damage. That leaves the decision to the person at the gate. In this run the author's Refuse was rejected by the gate's origin check (fixed afterwards in ADR-0022), so no refusal was recorded and the gate timed out. W3C technique H67 uses an empty alt only for images that assistive technology should ignore. The community-authored `a11y-specialist-skills` knowledge base (reviewed read-only at commit `54fda4a`; not installed or used by A11yProof) likewise treats an empty alt as a claim that needs evidence, not a safe fallback.

**The decision: [AUTHOR]** choose one of ship, narrow, defer or stop, in your words, with: the rejected alternatives and why; the condition and the owner if you defer; who may revisit it; what evidence would change it; the review date; and one sentence on what this packet does **not** establish.

## 5. Which part is Claude's and which is mine

Written in labelled parts, so the judgments are separable.

**What Claude produced.** The candidate projects; the draft of the brief; `CLAUDE.md`; the formal contract (`CONTRACT.md`), the typed interfaces and the initial test suite (15 test files), written from the brief I approved; all code in `src/` and `test/`; the decision records; the premortem's scenarios; the reviews and experiments; the saved runs and the evidence manifest; drafts of the packet documents.

**What I added that the packet could not show.** The record above (section 3). **[AUTHOR]** Add what you know that the documents do not.

**Why the evidence should be trusted.** **[AUTHOR]** Cite rows of [07-evidence.md](07-evidence.md), not confidence.

**Why this is the right action for these people.** **[AUTHOR]**

**The recommendation I sign.** **[AUTHOR]**

## 6. The controlled recovery, cited

The controlled failure the assignment asks you to recover from is PF-04. The scripted execution is recorded in [PREMORTEM.md](PREMORTEM.md); the recovery that was reviewed is the fixes in [DECISIONS.md](DECISIONS.md) ADR-0013 to ADR-0019. **[AUTHOR]** Say what you decided after the failures the reviews found, and whether any of them reopened an earlier decision.
