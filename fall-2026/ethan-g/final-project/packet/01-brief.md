# Brief

## The need

AI can write data-quality checks that look complete and pass on clean data. Nobody then knows whether they'd catch real bad data, because a check that flags nothing on a clean table is indistinguishable from one that checks nothing. DataSentry tests that. One Claude agent sets an exam of planted defects, plain code plants them, a second Claude agent writes pandera checks without seeing the exam, and an independent scorer marks the checks against the answer key ([CONTRACT.md §1](../CONTRACT.md#1-what-it-is-for-and-who-owns-what)). My October pitch tested one Claude session against five fixed defect types. What changed since then is [in the README](../README.md#changed-since-the-october-pitch).

## Who owns it

I do. The [contract](../CONTRACT.md#1-what-it-is-for-and-who-owns-what) lists the decisions that are mine and never Claude's:

- the contract, the pass line, the budget and the plan-check thresholds;
- the data, the clean copies and the frozen held-out sets;
- the scorer;
- whether to stop a run at the stop point;
- every approval, refusal or deferral at the gate;
- anything that leaves my machine.

Inside the system, Claude plays the planner and the writer. Neither role decides anything that is mine. My gate decisions and their reasons are in [approved/gate-log.jsonl](../approved/gate-log.jsonl).

## Who is affected

The people affected are whoever would rely on the checks: a data engineer who adds them to a pipeline, and the team that trusts the table because the checks pass. If the checks miss bad rows, that team gets wrong numbers with a green light. Nobody in the data is affected. The NYC TLC trip records are public, and the five columns DataSentry uses hold only times, passenger counts, distances and fares, with no names or other identifiers. Every source and file is labelled in [the data boundary](02-data-boundary.md).

## What success looks like

My definition of success, set before the runs:

- **The pass line** ([CONTRACT.md §9](../CONTRACT.md#9-the-pass-line)): in development, every planting in the plan is caught on both seeds, with 0 good rows flagged, 0 column-level failures, 0 crashing checks and no error.
- **A person's yes at the gate**, bound to what I was shown.
- **Approved checks holding on a month nobody opened** ([CONTRACT.md §16](../CONTRACT.md#16-how-success-is-judged-and-what-it-is-not-for)): 5 of 5 defect types caught, 0 good rows flagged, 0 crashes and 0 column-level failures.
- **Gate criteria fixed in advance** ([predictions-v2.md](predictions-v2.md)).

What happened:

- **Three yellow runs met the pass line, and I approved only one.** yellow-v2-1, yellow-v2-2 and yellow-v2-3 each caught 18 of 18 on both seeds. I deferred v2-1 and v2-3 under my gate criterion 3, so passing didn't mean automatic approval.
- **The approved run held on June.** yellow-v2-2's checks (seeds [25](../runs/2026-12-18_043719_yellow-v2-2/round1/harness-score-25.json) and [99](../runs/2026-12-18_043719_yellow-v2-2/round1/harness-score-99.json)) then caught 5 of 5 on June 2026 with 0 good rows flagged ([record](../approved/2026-12-18_043719_yellow-v2-2/heldout-yellow-2026-06-v2.json), [run report](../results/run-report.md)).
- **Version 1's unseen month didn't meet this definition.** On February 2025, the approved checks caught 5 of 5 but flagged 1 good row, a 1,702-mile trip ([record](../approved/2026-12-17_202751_controlled-failure-rerun/heldout-yellow-2025-02.json)). The success line was a real test, and one attempt failed it.

The June result has three caveats, all in [my audit note](09-audit-note.md):

- **The gate screen under-reported.** I approved from a screen that listed 3 untraced thresholds instead of 7 and showed none of its date warnings (notices, not violations) (finding 2).
- **5/5 barely separates runs,** because the planted out-of-range values are easy to catch (finding 5).
- **The green transfer isn't proven.** green-v2 met its pass line, but I refused it at the gate, so green October was never scored.

## What it is not for

- **It doesn't clean or fix data.** It tests checks, and I decide what counts as a defect ([CONTRACT.md §16](../CONTRACT.md#16-how-success-is-judged-and-what-it-is-not-for)).
- **It doesn't run in production.** It's a test harness, run by hand, with one person at the gate.
- **It isn't proven beyond NYC taxi tables.** Getting a new table ready is still done by hand ([README, Known limits](../README.md#known-limits)).
- **It isn't a benchmark of Claude.** Both agents are Claude, and one run is one result.

## What would make it inappropriate

- **Reading a pass as proof** that the checks catch every real problem. The planted defects stand in for real ones, and a pass doesn't prove the data is safe ([CONTRACT.md §16, "What a pass does NOT prove"](../CONTRACT.md#16-how-success-is-judged-and-what-it-is-not-for)).
- **Using it on personal data** without a new data boundary. [The current boundary](02-data-boundary.md) covers public records only.
- **Merging checks without reading the gate view,** or treating the gate as proof that a person decided. I approved yellow-v2-2 in about 71 seconds from an incomplete view, and the gate's guard protects against accidents, not against someone at the keyboard ([audit note, findings 2, 7 and 12](09-audit-note.md)).
- **Trusting the headroom rule's minimum as a good limit.** Writers set limits from the rule's own arithmetic, and only my gate criteria caught it ([README, Known limits](../README.md#known-limits)).
