# 05 · Gates

**Previous:** [04 plan](04-plan.md) · **Next:** [06 premortem](06-premortem.md)

## What reaches a person (DECISIONS 6)
An incident goes to the review queue if any run broke the contract, failed the checker (including the v2 seen
check), said `insufficient_evidence`, or if its runs disagree on the cause ([citeline/gate.py](../citeline/gate.py), `review_reasons`).

## What the approver sees, and how the decision is bound to it
[citeline/review.py](../citeline/review.py) renders an **evidence card**: each run's cause, cited lines and checker
verdict, the cited lines printed from the log, and why the incident is there. The card's SHA-256 is shown with it.
At the moment of decision, the card is rendered again from the saved run; if its hash differs from the one shown,
the decision is **rejected** (`gate.decide`). The decision record stores the hash.
- Proven live: controlled failure A ([evidence/05](../evidence/05-controlled-failure-tamper.txt)). The control
  decision was recorded; the tampered one was rejected.
- The card is deterministic: the hash shown in controlled failure A for abl-04 equals the hash in my real
  abl-04 decision from the day before.
- Limit: the hash detects a card that changed **after it was shown**. Someone able to rewrite both
  `summary.json` and `decisions.jsonl` could change both; this is tamper-evident, not tamper-proof.
- `--all` lets the reviewer open incidents nothing flagged, used to review the recovery in controlled failure D.

## Every gate decision in this project
| Run | Incident | Decision | Card SHA-256 (first 12) | Record |
|---|---|---|---|---|
| held-out set 1, v1 | abl-01 | approve | `b6fd8e803b34` | [decisions](../results/heldout-claude-20261215T160742Z/decisions.jsonl) |
| | abl-02 | refuse | `ff83685a5c0f` | |
| | abl-03 | approve | `85d7e8dd4b87` | |
| | abl-04 | refuse | `e10ae2bbc4ce` | |
| | abl-05 | approve | `5abf78c59f0c` | |
| held-out set 2, v2 | abl-06 | approve | `d6ace1168129` | [decisions](../results/heldout2-claude-v2-20261218T154508Z/decisions.jsonl) |
| | abl-07 | refuse | `3338b6618347` | |
| | abl-08 | approve | `be739caab946` | |
| | abl-09 | approve | `a0496cb58d19` | |
| | abl-10 | approve | `41acfbc3a3de` | |
| controlled failure D, trigger | dev-02 | refuse | `c2b764b99977` | [decisions](../results/controlled-failure-premortem-20261218T165400Z/trigger/decisions.jsonl) |
| controlled failure D, recovery | dev-02 | approve | `48fc4066c933` | [decisions](../results/cf-d-recovery-claude-v2-20261218T192713Z/decisions.jsonl) |

The reasons in each record are mine, typed at the gate. The scripted decisions in controlled failure A are
signed "scripted (controlled failure A)" and live in their own folder, so they cannot be mistaken for mine.
