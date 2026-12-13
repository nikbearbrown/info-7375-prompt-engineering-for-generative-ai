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

## 2. The review

A fresh Claude Code session (model claude-opus-5-5) reviewed an export of commit 3c15276f between 09:57:55 and
10:01:46 ET, with read-only tools and this file withheld; its tool log shows it never opened it. It reported 11
findings: [reviewer-findings.md](../evidence/audit/reviewer-findings.md "expects: I found 11 problems, ranked most serious first").

## 3. Siddi's judgment of each finding

Pending. At 10:10 ET Siddi wrote: "I need to see the actual 11 findings before classifying them as genuine or false
positives."

## 4. Gap Account (Siddi, 10:10 ET, verbatim)

> The reviewer could examine my code, documentation and saved evidence, but it couldn't verify everything that happened outside the repository. It couldn't independently confirm whether I personally checked the job postings, understood every code change or made every decision without AI assistance.

## 5. What to fix and what to leave open (Siddi, pasted 10:10 ET, verbatim)

> Based on the problems already identified during JS5, my preferences would be:
>
> | Known issue | My decision | Reason |
> |---|---|---|
> | Approval policy and implementation inconsistency | Fix today | The documentation should accurately reflect how real and seeded approvals are handled. |
> | Missing support for "7 or more years" | Fix today | This is a known weakness with a specific regression test that can be added. |
> | Unsupported Radar location claim | Keep removed | I don't have sufficient evidence to support it. |
> | Keyword-based false positives | Leave open | Improving semantic filtering requires broader testing rather than another rushed rule change. |
> | Lack of positive evaluation cases | Leave open | The current evaluation demonstrates skipping unsuitable jobs, not retaining suitable ones. |
> | Excessive deferrals | Leave open | I need more supervised runs before changing the filtering thresholds. |
> | Incomplete personal code review | Document honestly | Passing tests cannot substitute for my own understanding of the implementation. |
>
> I would prioritize problems affecting approval integrity and evidence accuracy.
