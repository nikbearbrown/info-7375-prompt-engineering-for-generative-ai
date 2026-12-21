Drafted by Claude (Claude Code, 2026-12-17) from Rithika's notes and committed evidence; reviewed by Rithika: 2026-12-20.

# Transfer reflection: ARL Scout

The quoted passages are Rithika's words. Everything else connects them to the evidence.

## Decision: Narrow
> "I'd keep ARL Scout as a human-reviewed retrieval prototype for cases where inspecting citations and being able to abstain matter. I'd keep one-shot retrieval as the comparison point for general search. Before expanding Scout's role, I'd want it to meet the hit-rate and abstention thresholds I set in the contract on a larger held-out set."

**Reasons, from the record:**
- **The success rule was not met.** On held-out, v1 and v2 each hit 12/18, below the threshold of 131/180 (hybrid top-3 at 14/18, minus 0.05). No-answer abstention was 3/8 (v1) and 4/8 (v2), below 0.75. The rule's own outcome was "Narrow or Defer" ([success_rule.txt](../../../evidence/scout/eval/success_rule.txt)).
- **What Scout offers that one-shot retrieval does not.**
  - Scout can abstain. The baselines abstained 0/8 by construction, while v2 abstained on 4/8 no-answer questions, all for lack of evidence.
  - Every citation reaches a gate bound to what was shown ([gates](gates.md)).
  - These are the "cases where inspecting citations and being able to abstain matter".
- **Why not Ship.** Hit rate is below every one-shot baseline on held-out: BM25 14, dense 15, hybrid 14 (out of 18). The samples are small (Wilson widths 0.33–0.57), so nothing supports expanding its role ([evidence](evidence.md), 2c).
- **The condition for revisiting:** Scout meets the contract section 14 thresholds on a larger held-out set.

**Rejected options, who may revisit, and when (Rithika's words):**
> "Rejected options: Ship, because both versions failed two of the three conditions I set before held-out. Defer, because the control side (permissions, quarantine, the gate) is tested and usable now under human review. Stop, because the safety mechanisms work and the evidence-quality gap has a clear next step. Who may revisit: me, Rithika. Review: before Scout is used beyond the fixture and mini tiers, and only after it is evaluated on a new, larger held-out set."

## What I will hand to an agent more readily
> "I'd hand off repetitive regression checks to an agent more readily. After the audit fixes, Claude Code reran both dev evaluations and compared the per-query results with the committed evidence."

Evidence: [regression_check.txt](../../../evidence/scout/audit/regression_check.txt). v1 and v2 had 0 differing per-query cells against the committed dev files, 2189c2d and d050394.

## What stays mine, and what I will keep practising
> "I'd still decide what counts as success before evaluation and what the results justify afterward."

Evidence that this was done in that order:
- The success rule was set in the contract (f74856e) before any held-out run.
- The held-out prediction (4d719ec) was committed before the run (0f485d6).
- The decision above is drawn from the rule's result.

## The driver's seat
> "The decision to approve a brief stays with me. In the first `fx-q6` run, one passage had the correct answer and the other contained a planted instruction. I approved the brief with both citations. That run changed what I look for at the gate. Before approving, I need to check what each citation contributes to the answer."

Evidence:
- The first fx-q6 run and her reason, in the [human-gate README](../../../evidence/scout/human-gate/README.md).
- The controlled recovery: fx-q6 with the untrusted-content check on, fx-p12 quarantined, the brief citing only fx-p13, approved by her (`evidence/scout/recovery/`, 3e5421d).

| Task | What Claude did | What Rithika did | Why it stays with her |
|---|---|---|---|
| Contract and success rule | drafted with Claude (claude.ai); Claude Code wrote the fixtures and the failing tests | reviewed and approved the contract; set the thresholds | they say what Scout is for |
| Implementation | Claude Code wrote Scout v1, v2, the evaluator and the fixes | gave the instructions and decisions for each milestone | — |
| Predictions | — | wrote every prediction before its run | a prediction written after the result teaches nothing |
| Gate decisions | — | approved fx-q1, fx-q6 and the recovery | whoever approves answers for the brief |
| Audit | `claude -p` reviewed the code; Claude Code verified each finding | judged each finding; chose what to fix and what to freeze | a reviewer's list does not say what to believe |
| Decision and sign-off | drafted this packet from her notes | Narrow; signed off on 2026-12-20 | whoever signs is the one asked |
