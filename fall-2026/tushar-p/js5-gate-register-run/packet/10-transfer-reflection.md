> Drafted by Claude Code from my decision and FRICTIONAL.md; reviewed and accepted by Tushar Patel, 2026-12-10.

# 10 Transfer reflection

The options are laid out in [DECISION.md](../DECISION.md): ship, narrow, defer or stop, each with evidence for and against. My decision is **Narrow** ([DECISION.md, Decision](../DECISION.md#decision)). I use the agent as a read-only proposal and checklist, and I verify each posting on the employer's site and judge its fit myself before acting.

## What I will hand to an agent more readily

Rechecking saved evidence against a frozen rule set and reporting every mismatch with its file and offset ([DECISION.md](../DECISION.md#one-task-to-hand-to-an-agent-more-readily)). The record shows this kind of work done well:

- The post-review sweep assessed all 955 live day-2 postings with 0 harness errors.
- The fresh-workspace rerun repeated all 24 controlled decisions.
- The one harness defect, the C21 scorer, was visible in the saved results and was fixed under review ([APPROVAL-AMENDMENT-1.md](../APPROVAL-AMENDMENT-1.md) → [RECOVERY.md](../evidence/recovery/RECOVERY.md) → [RECOVERY-REVIEW.md](../RECOVERY-REVIEW.md)).

The limit I take with me: the independent check caught 7/7 only after the miss was already visible in the evidence sheet (REVIEW F03). An agent can recheck evidence against rules, but the rules and the expected labels have to come from me first.

## What I will keep practicing myself

Writing the expected labels and the approval rules before any code exists, and judging each disagreement and each posting's fit ([DECISION.md](../DECISION.md#one-task-to-keep-practicing)):

- My frozen labels (`b3da3ac6`) were the only check by a different hand from the code.
- The judgments no test supplied were mine: rejecting the location exception for 7292520, and correcting my own "G1 or G2" claim in the amendment.
- Fit is the clearest case. I left 8243617 off the live picks as a keyword-score weakness, and the gate later allowed it ([post-review §1](../evidence/post-review/RESULTS.md#1-f01-keyword-only-postings-through-the-gate)).

## A decision that stays human

The typed yes. On 2026-12-09 I copied the wrong 64-hex value (the Stripe source hash) from the review screen, and the gate recorded `later` and wrote nothing ([LIVE-RUN.md](../evidence/live-run/LIVE-RUN.md#sessions)). The exact-match rule failed safe. The lesson for the next version is the one in FRICTIONAL.md: the prompt should not make me copy a fingerprint from a screen full of similar hashes.

## What this reflection does not claim

No live approval, execute or write ever ran in JS5. No posting is known to be open today or to sponsor. The sponsorship fix is scored only on the rows it was built from.
