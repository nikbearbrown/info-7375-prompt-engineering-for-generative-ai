# Gates

There is one human gate in DataSentry ([CONTRACT.md §14](../CONTRACT.md#14-the-human-gate-one-gate)). Two other human controls sit around it: the stop point before the writer starts, and the after-approval scoring that only an approval unlocks. This page is about the gate first.

## The gate (CONTRACT.md §14)

### What I see

The gate opens only in a terminal, never inside Claude Code, and shows me one screen, saved as `runs/<run>/gate/view-*.md`:

- the scorecard: the development results and, for yellow, the yellow October result scored before the gate. The after-approval sets are never shown, because they are scored only after an approval;
- the checks' code, and the diff against the last approved checks;
- the sources each rule cites, and every threshold code couldn't trace to a source;
- the plan, by defect type and column, with any "not applicable" listed first;
- the agreement report;
- every rule dropped or loosened during the run, with Claude's stated reason;
- since version 2, a warnings section: every date limit, and any upper limit close to the development maximum. The gate refuses to open on checks that break the headroom or date rule.

### What a decision is bound to

A decision is recorded in [approved/gate-log.jsonl](../approved/gate-log.jsonl), bound to:

- the sha256 of the checks;
- the sha256 of the plan and spec;
- the hashes of the data the checks were scored on, including yellow October;
- the scorer's git commit;
- the contract's sha256;
- both model ids;
- the run id and its final round.

The sha256 of the exact view I was shown is recorded with the decision too. The after-approval scorer checks it, but `--verify` doesn't, so it isn't part of what an approval is bound to ([audit note, finding 12](09-audit-note.md)).

To approve, I have to type the checks' sha back. An approval stops counting if anything it's bound to changes, so even a one-character edit to the checks or the contract voids it.

### What I can decide

Approve, refuse or defer, with a reason in my own words. Only an approval copies the checks to `approved/<run>/` and unlocks the after-approval scoring. Nothing is applied to live data, sent anywhere or published.

## Every decision I made at the gate

Reasons are quoted as I logged them, typos included.

| Run | Decision | My reason, as logged | View | October influenced |
|---|---|---|---|---|
| controlled-failure-rerun (v1) | approve | "It meets all conditions in the contract and the checks are sensible…" | [view](../runs/2026-12-17_202751_controlled-failure-rerun/gate/view-2026-12-17_203004.md) | not asked |
| final-2 (v1) | refuse | "it failed my success bar on the frozen set and it breaks a writer rule" | [view](../runs/2026-12-17_214710_final-2/gate/view-2026-12-17_215925.md) | yes |
| yellow-v2-1 | defer | "Criteria 3 not met as i intended" | [view](../runs/2026-12-18_042439_yellow-v2-1/gate/view-2026-12-18_043028.md) | no |
| yellow-v2-2 | approve | "All conditions passed" | [view](../runs/2026-12-18_043719_yellow-v2-2/gate/view-2026-12-18_044041.md) | not asked |
| yellow-v2-3 | defer | "Criterin 3 not met clearly" | [view](../runs/2026-12-18_044744_yellow-v2-3/gate/view-2026-12-18_045016.md) | no |
| green-v2 | refuse | "Criterion 3 not met" | [view](../runs/2026-12-18_045416_green-v2/gate/view-2026-12-18_045740.md) | not asked |

Time from the screen being written to my decision, in version 2:

- yellow-v2-1: about 5 min 44 s (04:30:28 to 04:36:12);
- yellow-v2-2: about 71 s;
- yellow-v2-3: about 53 s;
- green-v2: about 54 s.

I had planned 5–10 minutes per gate ([version-2-decisions.md](version-2-decisions.md)). Only the first gate came close.

## What separated yellow-v2-2 from the deferred runs

My criterion 3, fixed before the runs ([predictions-v2.md](predictions-v2.md)), was that every upper limit's comment gives a reason for its size, not only that it clears the 25% headroom rule. All three yellow runs set the same passenger limit (9). On distance and fare, their comments said:

- **yellow-v2-1** (200 miles, $1,000): "limit 200 is far above it", "limit 1000 is far above it". "Far above" doesn't say how far, or why that number.
- **yellow-v2-2** (100 miles, $600): "limit 100 is >2x above it", "limit 600 is 2x above it", and "limit 9 is 50% above it" for passengers. Each comment states the margin it chose.
- **yellow-v2-3** (100 miles, $500): "limit 100 is >25% above it", "limit 500 is >25% above it". These only say the limit clears the rule, which is exactly what criterion 3 says is not enough.

I took a stated margin (2× the maximum) as a reason for the size, and "far above" or ">25% above" as not one. The difference is thin. None of the three explains why 2× is the right margin, or why 100 miles rather than 200, and v2-1's limits were more generous than v2-2's. I didn't write this distinction down at the gate, so the log can't show it ([audit note, finding 8](09-audit-note.md)). This page is the first place it's written.

## The two deferrals, not revisited

I left yellow-v2-1 and yellow-v2-3 deferred and didn't approve either of them afterwards.

June 2026 is scored once in total, with the first yellow run I approve ([version-2-decisions.md](version-2-decisions.md), section 4). Once I approved yellow-v2-2, June was spent, so approving a deferred run later would score nothing new. Revisiting them after seeing June's result, and after the review, would also mean deciding with information I didn't have at the gate, which is exactly the hindsight I fixed my criteria in advance to avoid. A deferral that stays a deferral is still a recorded decision.

## The other human controls

### The stop point (before the writer starts)

After the plan check accepts the plan, the run writes the spec and plan to `stop-point.json` and, since version 2, pauses for 3 minutes before the writer's first round and 1 minute before each later round. Creating `STOP` in the run folder stops it; pressing Enter continues early ([CONTRACT.md §7](../CONTRACT.md#7-the-stop-point)).

In version 1 there was no pause. In the controlled failure, 45 seconds passed between the stop point being written and the run ending, and I read the file only afterwards ([controlled-failure-stop-point.md](controlled-failure-stop-point.md)). In version 2, I pressed Enter late in yellow-v2-1 and almost at once in the other four runs. That comes from my terminal; the system records neither ([audit note, finding 7](09-audit-note.md)). I never used `STOP`.

### The after-approval scoring (after an approval)

I ran the after-approval scoring myself, once per approval:

- **February 2025, version 1:** the controlled-failure-rerun's checks caught 5 of 5 and flagged 1 good row ([record](../approved/2026-12-17_202751_controlled-failure-rerun/heldout-yellow-2025-02.json)).
- **June 2026, version 2:** yellow-v2-2's checks caught 5 of 5 and flagged 0 good rows ([record](../approved/2026-12-18_043719_yellow-v2-2/heldout-yellow-2026-06-v2.json)).

The scorer refuses an after-approval set before an approval, and refuses to score it a second time ([CONTRACT.md §15](../CONTRACT.md#15-must-never)). Green October was never scored, because I refused green-v2.

## Limits of the gate

The [audit note](09-audit-note.md) records three limits, all found by the independent review:

- **The view was incomplete for my one version 2 approval** (finding 2). Because of the constants gap, yellow-v2-2's screen listed 3 untraced thresholds instead of 7 and showed none of its 4 date notices. `limits.py` and `cite.py` aren't among the files an approval is bound to, so the approval still counts.
- **My time at the gate was short** (finding 7). After the first gate, I spent about a minute at each.
- **The gate protects against accidents, not against someone at the keyboard** (finding 12). The guard against an agent approving is an environment variable and a terminal check. `--verify` doesn't compare the saved view. Deleting a result file would allow scoring again. So an approval in the log shows that the gate was passed, not that a person read the screen.
