# 6. Premortem

Previous: [gates](05-gates.md) · Next: [evidence](07-evidence.md)

## The failure we predicted and then triggered

Full record: [controlled-failure.md](../controlled-failure.md).

**Prediction.** The model writes a number that is in no tool result (a difference, a percent or a saving).
The prompt forbids it. The user cannot tell it from Reminx data. In the terminal and the web app no check
stopped it.

**Why we expected it.** It happened twice before, with no attempt to cause it: dev case `rank-ng-50#1`
(2026-12-17) and held-out case `ho-history-in-1000#1` (2026-12-20).

**Honest order of events.** The prediction was written before the triggers, but it was not committed
before them. Claude ran the offline trigger at 01:49:37 UTC and the owner ran the live trigger at
01:51:53 UTC on 2026-12-20. Commit `a3ebdd7` holds the prediction and the results together.
So the repository cannot prove that the prediction came first. The text of prediction P2 was not changed after the run.

| Prediction | Result |
|---|---|
| P1: offline, the scripted computed numbers reach the user and the check lists them | held (certain by design) |
| P2: live, at least 1 of 5 answers has a flagged number | **wrong: 0 of 5**. The model refused to compute. |
| P3: the check misses integers without a decimal point or comma | shown by code inspection; later partly fixed ([review evidence](../review-evidence.md)) |

## Other failures predicted in the contracts before the code

These were written in [gate-contract.md](../gate-contract.md) (commit `b507447`) before the code, as rules with tests:

- An approval reused for a second alert (G4), a changed alert file (C2), a send to a chat not on the allow-list (C6), a bot token in error text (C7).

## Failures we expect and have not triggered

These are additional engineering risks identified during documentation. They are separate from the original prediction.

- A number copied from the wrong provider or row. The checker passes it, because the number is in the data.
- A source changes its response format. Ingestion rejects rows, data goes stale, and the agent must say the data is old (dev and held-out cases `stale` cover the agent side with changed copies of API responses).
- A source blocks Reminx or changes its terms. Ingestion stops that provider; the comparison loses it with no warning beyond the data-status issues.
- The live repair pass does not remove the numbers. Only a scripted repair was shown.
