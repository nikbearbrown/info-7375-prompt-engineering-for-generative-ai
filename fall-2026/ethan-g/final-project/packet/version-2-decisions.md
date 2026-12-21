# Version 2 cleaning rules

Decided 2026-12-18, before any version 2 run.

**Evidence:** results/2026-12-18-v2-cleaning-evidence/counts.json. It counts only the September development months (yellow: yellow_tripdata_2026-09.parquet; green: green_tripdata_2026-09.parquet). No held-out month was opened. Each count is the number of rows a rule would remove from the whole month after the version 1 rules have run. Each rule is counted on its own, so one row can appear under more than one rule. After the version 1 rules, yellow September has 2,671,501 rows and green September has 37,697.

**Where these rules apply.** They decide which rows count as "good" in every version 2 clean copy: yellow development, yellow October (rebuilt), the new unseen month, green development and green October (rebuilt). The rules are identical for every table and every month. Nothing is adjusted per table. In every clean copy, the rules run on the whole month first, and the 10,000-row sample (seed 7375) is taken afterwards. So a row these rules remove can never be sampled.

**Kept from version 1:**

- no missing value in the five columns;
- fare_amount ≥ 0;
- drop-off at or after pick-up.

**Added, because each one describes a trip that can't be real:**

- Exact duplicate rows, judged on the five columns DataSentry uses: keep the first and remove the copies. A trip recorded twice is still one trip. This removes 528 yellow rows (0.02%) and 7 green rows (0.02%).
- Pick-up outside the file's month: a monthly file should hold that month's trips. This removes 22 yellow rows and 26 green rows.
- Trips longer than 24 hours: no taxi trip lasts a day. A trip that long is a meter left running or a recording error. This removes 17 yellow rows and 1 green row.
- Trips over 200 miles: I judge a metered taxi trip over 200 miles to be a recording error. This removes 9 yellow rows and 1 green row.
- Average speed over 100 mph, counted only when the duration is above zero. Speed is distance over duration. A city taxi can't average that speed, so either the distance or one of the timestamps is wrong. This removes 604 yellow rows (0.02%) and 98 green rows (0.26%).

The 200-mile and 100-mph limits are my own judgments, not physical constants. I set them well above anything a real trip would reach, so that they remove impossible rows and not merely long ones.

**Kept as good, because they're unusual but probably real:**

These are probably cancelled, voided or very short trips. Removing them would make the clean copy tidier than a real month, and checks fitted to it would then flag real rows in a normal month.

- Trip distance 0: yellow 35,293 (1.32%), green 1,450 (3.85%).
- Passenger count 0: yellow 10,486 (0.39%), green 573 (1.52%).
- Duration under 1 minute: yellow 80,199 (3.00%), green 1,529 (4.06%).
- Fare 0: yellow 1,516 (0.06%), green 74 (0.20%).

**Candidates I considered and didn't adopt.** counts.json also counts some tighter cuts:

- duration over 3 hours (yellow 808, green 107);
- distance over 50 or 100 miles (yellow 460 and 29, green 9 and 2);
- speed over 60 mph (yellow 1,139, green 126);
- fare over $500 (yellow 56, green 2) or over $1,000 (yellow 4, green 0);
- passenger count over 6 (yellow 2, green 16).

They mark trips that are rare, not trips that are impossible. A check may reasonably treat them as suspicious, but the clean copy shouldn't settle that question for it.

**My judgment call:**

Trips with zero duration but a distance above zero: yellow 47,248 (1.77%), green 1. I keep these as good. At almost 1.8% of a yellow month, they're too common to call errors without knowing the cause. A check that flagged them would flag tens of thousands of rows in a normal month. The speed rule doesn't touch them, because it applies only when the duration is above zero. I'll list this as an open question in the audit note.

**What these rules are not based on:** what the writer's checks did in version 1. Each rule describes what a valid trip is, not what some check flagged. The limits also aren't copied from any check's limit. If the clean copy used a check's own number, the scorer would be grading the checks against themselves.

**Frozen:** these rules are fixed for all of version 2, and no version 2 result can change them. Changing them would take a new, dated decision and a fresh unseen month to test on.

# Version 2 decisions

All four decided 2026-12-18, before any version 2 run.

## 1. The new unseen yellow month (scored only after approval)

The version 2 after-approval set is yellow June 2026, and I have never opened it. The only yellow months the repo has ever used are January 2025, February 2025, September 2026 and October 2026. No June 2026 file or reference exists anywhere in the project.

It's built like every version 2 set: apply the version 2 cleaning rules to the whole month, take a 10,000-row sample with seed 7375, then add the same plantings as the other held-out sets. It's frozen in the version 2 manifest before any version 2 run. It's scored once, and only with checks I have approved.

I chose June as a middle distance. It's a summer month three months before development, so it tests whether the checks survive a change of season. February 2025 was 19 months before development, which made it the harder test. A month right next to September would be easier still. I'd rather have a test that checks something real than one built to be passed or one built to be failed. If June is passed, it shows the checks hold across a season, not across years. If the automated download is blocked, I'll download the file myself.

**The other version 2 sets:**

- Yellow October 2026, rebuilt under the new rules, is scored before the gate, as in version 1. I see it at the gate, so it isn't unseen and isn't the after-approval test.
- Green October 2026 was frozen in version 1 but never scored, because the green run didn't meet the pass line. It's rebuilt under the new rules and scored once, only after I approve a green run.

## 2. The headroom rule and date windows

**Upper limits:** every upper limit in the checks must be at least 25% above the largest value in the development clean copy. For example, if the largest trip distance is 150 miles, the limit must be 187.5 miles or more.

The 25% figure is my judgment. The rule covers every upper limit a check sets on a column, including the largest value in a list of allowed values. Limits inside custom checks, such as a limit on trip duration, aren't examined by code; the gate shows them for me to judge. The rule is measured against the version 2 development clean copy, the same sample the writer's column profiles describe. Lower limits aren't affected: a lower limit like fare ≥ 0 comes from what a valid trip allows, not from the sample.

The rule still leaves the planted out-of-range values far beyond the limit. Those are about 1,000 times the column's largest value ((max + 1) × 1000), so it doesn't make a planted defect uncatchable.

**Date windows:** a date limit is allowed only if it is at least 365 days before the earliest pick-up, or at least 365 days after the latest drop-off, in the development clean copy. A check may require a date to be present and the drop-off to be at or after the pick-up. It may not limit trips to a month or a year. The 365 days is also my judgment.

**How it's enforced, three times:**

- Prompt: the writer is told both rules.
- write_checks: refuses checks that break them and gives the reason, so the writer can fix them in the same round.
- The gate: checks again and won't open on checks that break them.

**Why:** in version 1, final-2's upper limits equalled the September maximums exactly (6 passengers, 100.26 miles, $500). Its September date window made October flag all 10,000 good rows. A limit with no room above this month's largest value is fitted to this month, not to the table.

**Against version 1:**

- The approved rerun (9 / 500 / 2,500 against maximums of 6 / 100.26 / 500) would pass.
- final-3 (9 / 250 / 1,000) would also pass.
- final-2 would fail on every limit.
- The completed green run (2026-12-17_224210_green) would be refused. Its window was the 2026 calendar year: pick-ups from 2026-01-01 to 2027-01-01, drop-offs to 2027-01-02. That ends about 92 days after the development data, and it starts well within 365 days of it.

Version 1's results are the reason for this rule. They don't set any of the cleaning rules.

## 3. The stop point

The run now pauses at the stop point: for 3 minutes before the writer's first round, and for 1 minute before each later round. While it waits, the terminal shows how much time is left and how to stop. Creating a file called STOP in the run folder stops the run, and the file's text is recorded as the reason. Pressing Enter continues early.

If the run has no terminal attached, for example when it's started in the background or from a script, it still waits the full time and can still be stopped with STOP. Only the early continue is lost. A run never skips the wait because no one can see it. This applies to live runs. Replays of recorded runs and the automated tests don't wait, because no agent is working during them.

**Why:** in version 1, the stop point was a file the run wrote and never waited on. In the controlled-failure run, 45 seconds passed between the file being written and the run ending. I didn't read it until afterwards, so I couldn't act on it (packet/controlled-failure-stop-point.md). Three minutes is my judgment of enough time to read the inferred spec and the plan and decide.

**Cost:** with up to three rounds, each run takes about 3–5 minutes longer. I'd rather pay that than have a control I can't use.

## 4. The version 2 runs, declared in advance

I'll run these in this order, and I'll write my predictions for each before running any of them.

- **yellow-v2-1:** a normal run. If it meets the pass line, it goes to the gate. If I approve it, its checks are scored once on yellow June 2026.
- **yellow-v2-2 and yellow-v2-3:** the same setup, repeated. Each one that meets the pass line goes to the gate. June is scored once in total, not once per approval: only the first yellow run I approve is scored on it. Later approvals are recorded with their October results, and June is never scored again. Reading June a second time would make it a seen month, and a second score would mean choosing between June results.
- **yellow-v2-no-categories:** one labelled experiment, with the six defect kinds left out of the writer's prompt. That's a departure from contract section 3, which says the prompt describes them. So this run isn't gated and never scores an after-approval set. It's still scored on yellow October, which is seen anyway, so it can be compared with the normal runs. That October score is reported as the experiment's result only and doesn't count toward any approval.
- **green-v2:** one run, untuned. If it meets the pass line and I approve it at the gate, its checks are scored once on green October 2026.

**Rules for these runs:**

- I won't repeat a run because I don't like its result. A run that misses the pass line is a result.
- A run that fails because of a harness bug may be run again once. The new run is labelled as a rerun, and the failed run is kept.
- No version 2 controlled-failure run. Version 1's stands.
- The planner's extras aren't part of version 2.
- Cut-off: if these runs aren't finished by Saturday 19 December, 10 pm, I stop and submit version 1, with the version 2 code labelled "started, not evaluated".
- Time: each run takes about 3–5 minutes plus the stop-point wait, and each gate about 5–10 minutes of my reading. Five runs and up to four gates fit before the cut-off.
