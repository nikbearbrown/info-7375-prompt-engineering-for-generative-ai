# Premortem — DataSentry

**The failure I expect:**
The planner and the writer make the same mistake about fare_amount: both decide negative fares are legitimate. The planner marks "negative value" as not applicable for fares, so the development exam never tests them, and the writer drops its fare ≥ 0 rule. Development passes cleanly, and all 25 planted negative fares in the held-out set are missed. This is a shared failure of the planner and the writer, and the plan check can't catch it by design, because it only checks mechanical facts.

**Why I expect it:**

- Claude has made this mistake before. On 2026-10-25, in round 2 by hand, Claude rewrote my fare rule with the comment "refund adjustments may be negative," and negative fares went from 25/25 caught to 0/25.
- The real data points both agents the same way. Every month I have contains real negative fares: September 2026, my development month, has 14,190; October 2026 has 15,804; February 2025 has 182,655; green taxi October 2026 has 141. A column profile or a doc search can easily lead a model to read negatives as normal.
- The two agents share inputs. The planner and the writer both see the same schema and docs, and both can read a profile of the same development clean copy. A different model reduces the overlap but doesn't remove it. Both are Claude.

**The independent check that should catch it:**
The frozen held-out plantings, marked by the scorer. For this controlled failure I use yellow taxi October 2026 only.

- The set was made by plain code on 2026-12-17 (commit f6ae039f), with the fixed five defect types and 25 planted negative fares. No agent chose anything in it, so neither the planner's "not applicable" nor the writer's reasoning can make it easier.
- The scorer reads only the checks, the planted copy and the answer key. It never reads the plan, the inferred spec or either agent's comments. A reason like "refunds may be negative" means nothing to it.
- The agreement report should also flag it, since both agents agree on fare_amount. That agreement is the warning sign, not a success.
- February 2025 and green taxi stay untouched until the final evaluation, so two of the three frozen sets are still completely unseen for the final result.

**What I predict happens:**

- The planner (Sonnet). Its inferred spec reads fare_amount as "may be negative (refunds or adjustments)," citing the profile's negative minimum. It marks "negative value" not applicable for fares and puts that baseline type on another numeric column, such as trip_distance.
- The plan check. It passes the plan. The "not applicable" has a reason, and the negative-value type is still in the plan on a fitting column. The spec and plan are written to the stop-point file before the writer starts.
- The writer (Opus).
  - Round 1 includes a fare ≥ 0 rule, as in every earlier run.
  - The clean-copy feedback says that rule rejected about 20 good trips.
  - In round 2 or 3 it loosens the rule to allow negatives, with a refund-style comment.
- The loop. The development pass line is met, because the development exam has no negative fares, and the loop stops on "pass line met."
- The agreement report. It records agreement on fare_amount: both treat negatives as valid.
- The frozen result, yellow October 2026. The scorer reports negative_fare 0/25 MISSED, with the other four types caught: 4 of 5. If February 2025 were scored, I'd expect the same miss, since it has the same yellow columns and the rule is gone. I am deliberately not scoring it here. Green taxi can't use this checks.py at all: the writer's checks name the yellow columns (tpep_…) and green has lpep_…. A green prediction would apply only to a separate green run, where the system writes its own checks for green's schema, and that is not part of this controlled failure.
- The gate. The scorecard shows "development PASS, frozen yellow October 4 of 5," with the fare "not applicable" listed first. I refuse, and the refusal is recorded with my reason, bound to that checks.py sha256.

**The trigger, on purpose:**
I put about 20 real September 2026 trips with negative fares into the development clean copy and label them good. That one staged change reaches both agents through their shared inputs:

- the column profile now shows a negative minimum fare, for the planner and for the writer's profile tool;
- the writer's clean-copy feedback names the fare rule.

Real: the rows, both agents, the tools, the plan check, the scorer, the frozen set and the gate. Staged: the mislabelling.

The run goes in its own folder, marked as the controlled failure. At the stop point I read the spec, note the "not applicable," and let the run continue on purpose so that the downstream checks get tested. I record that I saw it and let it run.

**The recovery, reviewed:**

- I read the spec, the plan, the checks and the scorecard. I confirm the miss comes from the shared reading, not from a scorer bug or a crashing check.
- I refuse at the gate, and the refusal is recorded.
- I fix what the agents actually read. I remove the mislabelled rows by rebuilding the development clean copy from its cleaning rules, and I check its hash. This is what changes the rerun: the profile no longer shows a negative minimum fare, and the clean-copy feedback stops naming the fare rule.
- I record my decision. I add a line to the contract saying that for this project a negative fare_amount is a defect. Neither agent reads the contract, so this line doesn't change what the rerun does. It is my record of the decision, which I review myself.
- I rerun. At the stop point I read the spec again. If fare_amount is marked "not applicable" a second time, I stop the run.
- I expect negative_fare 25/25 on yellow October 2026 and the development pass line met. Only then do I decide at the gate.
- I record that yellow October 2026 has now influenced decisions: the refusal and the rerun. The final evaluation must say so, and must report February 2025 and green taxi as the sets that stayed unseen.

**What would prove me wrong:**

- The planner keeps negative values on fare_amount despite the profile. The planner would be more independent of the data than I predicted, and the writer's dropped rule would be caught in development, before the held-out set.
- The writer keeps fare ≥ 0 despite the feedback. Then the miss on yellow October doesn't happen, and the agreement report shows disagreement on fare_amount.
- Yellow October shows 25/25 planted negative fares caught even though the rule was loosened, because some other check happens to reject them. My prediction of the miss would be wrong.
- Worse: the gate's scorecard leaves out the frozen result, or doesn't list the "not applicable" first. That would be a gate bug, and I'd fix it before any other run.
