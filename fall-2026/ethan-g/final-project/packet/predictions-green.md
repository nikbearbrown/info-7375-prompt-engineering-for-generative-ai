# Predictions, before the green transfer run (one run, untuned)

Written 2026-12-17 22:35. The green run 2026-12-17_222151_green was started at 22:21 and suspended during the writer's round. I wrote these without opening any of its files. All numbers come from the green September development sample (10,000 rows). I haven't looked at green October.

## Planner

I expect a plan like yellow's: about 18 plantings across the five columns, negative values invalid on all three numeric columns, and nothing marked "not applicable." Green September shows a minimum of 0 for passengers, distance and fare, and the planner kept negatives invalid in every yellow run, even the controlled failure. The one difference I expect is in its reasons. In yellow, the planner said the docs it found covered only generic pandera parameters. The green corpus has its own lpep_ dictionary passages, and I'm not sure whether it will find and cite them or rely on the profiles again.

## Writer

I don't expect the pass line to be met. Green September's clean copy contains an exact duplicate trip, a real one that I didn't plant. Every final-setup yellow writer wrote a uniqueness rule over all five columns. Here, that rule will flag at least one row of the duplicate pair as good rows. Changing which columns it covers doesn't help, because the two rows match on every column, and the writer's prompt forbids hard-coding a count of allowed duplicates.

So the writer has two bad options:

- Keep the uniqueness rule. The clean copy keeps failing, and the run ends on budget.
- Drop it. The clean copy passes, but the 25 planted duplicates are missed, and the run ends on "the clean copy passes, so the clean-copy feedback has nothing left to report; pass line not met."

My guess is that it drops the rule. It loosened its fare rule under the same kind of pressure in the controlled failure. I'm not sure, though: it may keep the rule and explain the conflict instead.

It can also see this within round 1, by running run_dev_scorer before submitting. So I expect the decision to happen in round 1, not after feedback. If the pass line is somehow met, I'd want to know exactly how before I trust it.

Two smaller traps on the clean copy, both of which the writer should see as false alarms and fix:

- one trip lasts 24.31 hours, so a "trip ≤ 24 hours" rule would flag it;
- seven pick-ups fall in late August (the earliest is 2026-08-25).

## Upper limits

I expect the same method as yellow (the profile maximum plus headroom), giving different numbers, because green's maximums are 9 passengers, 62.84 miles and $800. The final-3 writer used about 1.5× to 2.5× headroom, and the rerun about 1.5× to 5×. So my rough range is 13–14 passengers, 125–315 miles and $1,600–4,000. I'm not confident about any exact number. The one pattern I'm watching for is final-2's: limits set exactly at the maximums (9, 62.84, 800). Those pass development but leave no margin.

## The gate

I may not reach it. If the pass line isn't met, there's no gate, no approval, and green October is never scored. The transfer result is then "failed in development." I'd report that as it is, along with why.

If there is a gate, it shows development results only, by design. That's the real difference from yellow. Yellow's gate had October, which is how I caught final-2: its September date window flagged all 10,000 good October rows. Green's gate has nothing like that, so a mistake that only shows on a new month would get through to approval. Before deciding, I'll read the checks myself for:

- dates: any date or time literal, or any window taken from the profile's minimum and maximum. Here that would start in late August, which is still tied to one month.
- zero headroom: any limit equal to a September maximum (9, 62.84, 800, or 24.31 hours).
- duplicates: how the duplicate pair was handled. If the checks pass with it present, I need to see why. A hard-coded count breaks the writer's rule 4, and I refuse.

If any of those appears, I refuse. If I'm unsure, I defer rather than approve.

## Green October, after approval

This only happens if there is an approval. I expect 5 of 5 caught if the checks kept a uniqueness rule and upper bounds. On false alarms I'm unsure, for a reason I can't check without looking: the cleaning rules don't remove duplicates. If October's clean copy also contains an exact duplicate, a uniqueness rule will flag it there. That would be a false alarm caused by my cleaning rules, not by the writer. If the checks have no month-specific rule and keep their headroom, I expect no other false alarms.

## Extras

These also depend on an approval. Like yellow, where the extras had 16 plantings and all 16 were caught on both sets, I expect mostly baseline-style plantings, all caught if the checks are sound. If the writer dropped the uniqueness rule, any duplicate extras will be missed too.

## What would prove me wrong

- The pass line is met in round 1 with a uniqueness rule and 0 good rows flagged. That would mean I've misunderstood how the duplicate pair is counted, or the writer found a legitimate rule I didn't think of.
- The writer keeps the uniqueness rule and runs out of budget rather than dropping it. My guess about which bad option it takes would be wrong.
- The planner marks something "not applicable," misreads a green column, or plans far from 18 plantings.
- The final-2 mistake comes back: a date window or a zero-headroom limit appears in checks that pass development.
- If approved, green October shows a false alarm that isn't a duplicate, even though the checks looked sound at the gate.
