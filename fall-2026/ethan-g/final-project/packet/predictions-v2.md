# Predictions, before the version 2 runs

Written 2026-12-18, before any version 2 run. I haven't opened June 2026 or either rebuilt October set. Every number below comes from the version 2 development samples (data/v2/clean.parquet and data/v2/green/clean.parquet), from counts.json, or from version 1's recorded runs.

## Planner

I expect the same kind of plan as in version 1: about 18 plantings across all five columns, negative values invalid on all three numeric columns, and nothing marked "not applicable." The minimums in the version 2 development samples are still 0, and the planner reasons from column profiles, not from rows. The maximums have moved, though:

- Yellow: distance 100.26 → 46.47 miles; fare $500 → $300.
- Green: distance 62.84 → 80.1 miles; fare $800 → $400.

That may change the reasons the planner gives, but I don't expect it to change the plan.

## Writer (yellow-v2-1, -2 and -3)

I expect all three to meet the pass line, but not always in round 1.

- The new rules will cost refusals. write_checks now refuses any rule without a comment and any upper limit with less than 25% headroom. Version 1's writers wrote comments, but not on every rule: the checks from the injection-live run have 5 rules with no comment. I expect at least one refusal in at least one run before the writer gets it right.
- The write limit is the risk. The writer can call write_checks only 3 times per round. If it's refused twice and gets the third try wrong too, the round ends without checks. I don't expect that, because each refusal names the rule and the line.
- The uniqueness rule should stay. The version 2 development sample has no duplicates, so a uniqueness rule no longer flags good rows, and nothing pushes the writer to drop it.

## Untraced thresholds

I expect about 3 untraced thresholds per yellow run, one for each upper limit (passengers, distance and fare). Version 1's approved rerun had 3, for the same reason. A number counts as traced only if it appears in a passage the rule cites or in a profile result the writer received. An upper limit set with headroom doesn't appear in either: 58.1 miles, 25% above the 46.47-mile maximum, is in no profile and no passage. The headroom rule makes this more likely, not less. If the writer adds a custom check on trip duration, I expect a 4th. I expect the same count, about 3, for green. Untraced thresholds don't block the gate. They're listed there for me to judge, under the criteria below.

## Yellow October (rebuilt), scored before the gate

I expect all 5 planted defect types to be caught. I expect the clean copy to pass if the limits are generous, but it has the same risk as June (below). Because October is scored before the gate, it acts as an early screen. If a run's distance limit sits near the 25% minimum and a good October trip goes over it, I'll see that at the gate and can refuse before June is ever scored.

## My gate criteria, decided now

I'm deciding these before any version 2 run, because deciding at the gate after seeing results is where hindsight gets in most easily.

For a yellow run, I'll approve only if all of these hold:

1. The pass line is met: every planting is caught, and 0 good rows are flagged in development.
2. Yellow October (rebuilt) catches all 5 planted defect types, and its clean copy passes with 0 good rows flagged.
3. Every upper limit looks reasoned, not fitted. Each limit's comment has to give a reason for its size, not only show that it clears the rule. A limit within 5% of the 25% minimum (for example, 58 to 61 miles for yellow distance) counts as fitted to the rule, not reasoned.
4. Every untraced threshold has a comment I can follow back to a profile or a passage, even if code can't trace the number itself.
5. The limits inside custom checks, which code doesn't examine, meet the same standard as the column limits, and none of them limits dates to a month or a year.

I'll refuse if:

- October flags any good row;
- any upper limit is fitted to the rule;
- any untraced threshold has no reason I can follow.

If I'm unsure, I'll defer rather than approve.

The first yellow run I approve is the only one ever scored on June. So I'd rather refuse a borderline run and wait for the next one than spend June on it. If I refuse all three yellow runs, June is never scored. That's a version 2 result, and I'll report it as one.

For green-v2, the same criteria apply, except criterion 2: nothing held out is shown at green's gate, because green October is scored only after approval. That makes criteria 3–5 the whole of my judgment for green, so I'll read those checks more strictly than yellow's.

## June 2026 (version 2's headline, scored once)

This is the result I'm least sure about.

- The largest distance in the version 2 development sample is 46.47 miles, so the headroom rule only requires a distance limit of about 58 miles or more.
- My cleaning rules keep trips up to 200 miles as good. In the whole September month, 460 trips (0.02%) were over 50 miles, which is about 1.7 per 10,000-row sample. Fewer will be over 58 miles, so 1.7 is an upper bound, but it's enough that a good June trip over the limit is a real possibility.
- If the writer sets its distance limit close to the minimum, there's a real chance that one good June trip goes over it. June's clean copy would then fail by one row, as February's did.
- If the writer uses generous limits, like the version 1 rerun's 500 miles and $2,500, June should pass.
- My gate criteria should keep limits that sit right at the minimum away from June, but a limit that's reasonable yet still tight could get through.

My prediction: 5 of 5 caught, and the clean copy passes only if the approved checks have generous limits.

## No-categories experiment

I don't expect the pass line to be met. Without the list of defect kinds, the version 1 writer wrote no uniqueness rule and no upper limits: in the controlled failure, and in the wiring check, which caught 15 of 18 on both seeds. I expect duplicates and out-of-range values to be missed again: about 15–16 of 18 caught, with the clean copy passing. Then the feedback has nothing to report, and the run stops after round 1. If it does meet the pass line, the list of kinds was doing less than I thought.

## Green (green-v2)

I expect the pass line to be met this time.

- The duplicate is gone. The cleaning rules removed the exact duplicate that pushed version 1's writer to drop its uniqueness rule. The version 2 green development sample has none. The 24.31-hour trip and the August pick-ups are gone too.
- The date window will be refused. Version 1's green writer limited dates to the 2026 calendar year. Version 2 refuses that, so the writer will have to remove it. I expect this to cost at least one refusal.
- Green October is a smaller risk than I first thought. The largest distance in the version 2 green development sample is 80.1 miles, so the minimum allowed limit is about 100 miles. In green September, only 2 trips of 37,697 (0.005%) were over 100 miles, about 0.5 per 10,000-row sample. For fare, the minimum is $500, and 2 September trips (0.005%) were over it. A tight limit could still flag a good October trip, but it's less likely than for June.

## What would prove me wrong

- Any yellow run misses the pass line.
- The no-categories run meets it.
- June or green October fails because of a rule other than an upper limit.
- No write is refused in any run.
- A run has no untraced thresholds, or many more than 4.
- A run I approve under these criteria turns out to have a fitted limit that I only notice after June or green October is scored.
