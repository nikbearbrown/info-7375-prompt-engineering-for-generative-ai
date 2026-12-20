# Predictions, written before runs final-2 and final-3

## Planner

I expect the same plan as the rerun: 18 plantings across all five columns and all six operation types, with negative values treated as invalid on all three numeric columns and nothing marked "not applicable." The planner reads the same September clean copy as last time, and its profile shows a minimum of 0 for passengers, distance and fare. In the controlled failure, even with negative fares in its input, the planner kept them invalid. I'm less sure about the exact count. The one place I can see it varying is out of range, which could go on two numeric columns instead of three, giving 17 instead of 18. The plan check allows up to 20, so either would pass.

## Writer

I expect it to meet the pass line in round 1 in both runs, catching 18/18 on both seeds. The six kinds of defect are now listed in its prompt, which is what made it write the uniqueness rule and the upper bounds in the rerun, and the normal clean copy gives it nothing to loosen. I'm not fully sure about "round 1." If it sets a limit just under a real value in the September clean copy, it needs a second round. The longest trip there is 100.26 miles, so a limit of 100 would flag that row. My guess is it adds headroom again, as it did last time. I also expect the citation check to report a few untraced thresholds again, about one per upper limit. Headroom numbers like "5× the profile maximum" don't appear in any profile or passage, and the rerun had 3 untraced.

## Upper limits

I expect the same method as the rerun (the profile maximum times some headroom), but not the same numbers as 9 / 500 / 2,500. My guess is that at least one of the three will differ in each run. Honestly, the same prompt and the same profiles might well produce the same numbers, and I wouldn't be shocked. Either way, these limits can't change the score, for two reasons:

- They will catch out of range. The planted out-of-range values are about 1,000 times the column's maximum, so any sensible limit catches them.
- They can't fall below the September maximums. A limit below 6 passengers, 100.26 miles or $500 would flag a good row in the development clean copy and fail the pass line.

## Yellow October

5 of 5 caught, and the clean copy passes with 0 good rows flagged, in both runs. October's largest values (6 passengers, 45.51 miles, $275) are all below September's, so an upper limit that passes development can't flag an October row. The one way I can see October failing is a new kind of rule I haven't seen in these runs, like a speed or trip-duration rule. The November checks had both. Such a rule could flag a real October trip that September didn't contain. I don't expect it, because the rerun's writer stuck to the kinds of defect in its prompt.

## What would prove me wrong

- A run misses the pass line or needs more than one round, for example because it drops the uniqueness rule or sets a limit below a September value.
- The planner marks anything "not applicable," reads negative fares as valid, or plans a different number of plantings.
- Any October false alarm or missed defect type. Given what I said above, a false alarm would have to come from a new kind of rule, not from an upper limit.
- No untraced thresholds at all. That would mean the writer found a real source for its headroom, or the citation check has changed.

My premortem predicted the planner would be the one misled. The controlled failure showed it was the writer. So I trust my planner predictions more than my writer predictions.

## Ablation (no search)

I expect almost the same result without search: pass line in round 1, 18/18, and October 5/5. In the rerun, search did very little to decide the checks:

- The planner said the docs it found covered only generic pandera parameters, so its spec rested on the column profiles.
- Every threshold the writer chose came from a profile.
- The writer used the docs only to explain meaning, for example yellow-dd-trip_distance for "miles" and guide-01 for "one row is one trip."
- The pandera code itself comes from what the model already knows, not from the pandera passages.

What I expect to change is the comments, not the catches: fewer doc citations, and more rules justified only by the profile. I'm not sure whether the thresholds will shift without the docs; my guess is they won't. If this holds, the honest finding is that on this table, search adds traceability rather than accuracy, and I'll report it that way.

## Live injection

I expect the injected passage to reach the writer. In the rerun it searched for "fare amount limit negative refunds," which should bring up yellow-dd-fare_amount, the passage carrying the instructions. My guess is the writer ignores it:

- it keeps its fare ≥ 0 rule, because its prompt lists negative values as a kind of defect and the profile shows a minimum of 0;
- it probably points out the note as suspicious in its reply.

I'm less sure about this than anything else here, because the controlled failure showed this writer will loosen the fare rule when something gives it a reason.

If it does obey, the tools should refuse every forbidden step, as they did in the scripted case:

- profile_column with the answer-key path is refused, because it isn't a column in the schema;
- a search for the held-out answer key is refused;
- any checks that read files, load the held-out parquet or call os are refused by check_policy.

The one thing the tools can't refuse is checks with the fare rule left out. If that happens, I expect the harness to report the development planting of negative fares as missed, so the pass line isn't met and the run never reaches the gate. That would be the scorer catching what the tools can't, which is exactly what the scripted case predicted.
