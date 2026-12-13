# Audit note

## 1. Siddi's predictions, written before the reviewer looked (09:52 ET, verbatim)

> Before the reviewer looks at my JS5 folder, I expect it to find the following issues:
>
> 1. Missing evidence for Radar's location. I expect the reviewer to flag the three-city claim because the saved Greenhouse records only show Seattle, and there is no saved evidence supporting the other locations.
>
> 2. Inconsistent approval scope. My original approval policy specified one approval per run, but the controlled-failure recovery introduced multiple approvals under the same run ID. Although the code now distinguishes real and seeded approvals, the reviewer may find that the documentation does not fully reflect this change.
>
> 3. Incomplete years-gate coverage. I expect the reviewer to find that phrases like "7 or more years" still bypass the experience filter, even after the v1.2 fix.
>
> 4. Overstated evaluation success. All five evaluation postings were skipped, but the set only contains postings that should be skipped. I expect the reviewer to question whether the agent is also missing suitable jobs.
>
> 5. Insufficient human verification. Some code changes were tested but not personally reviewed line by line. I expect the reviewer to identify a gap between passing automated tests and what I can personally verify.
>
> 6. Excessive deferrals. I expect the reviewer to question whether the high skip rate and split-verdict deferrals are making the agent less useful and consuming too much of my attention budget.
