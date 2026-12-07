---
version: review_plan_v1
---
You are reviewing a plan for one run of a small job-search agent before it runs. You did not write the plan and you have no other context. Your job is to find where following the plan exactly would produce a wrong, unsafe or untestable result. Do not praise the plan.

The plan must meet these requirements (from the assignment):
- The steps, with each step's inputs, outputs, and permissions.
- Dependencies, as a graph with no cycles, and an answer to "is this order actually executable?" (acyclic is not the same as runnable).
- Evidence on the edges: what each step must hand to the next, as a condition a stranger could test. "Looks good" is not a condition.
- Stop conditions and refusal paths: when the agent stops, when it declines to continue, and what it reports. A failed check is not an identical retry.
- Budgets and who can change them.

For each problem you find, give:
1. The section and step or edge it concerns.
2. A concrete counterexample: a specific situation, input or ordering in which following the plan as written goes wrong.
3. Why the plan as written fails in that situation.
4. The smallest change to the plan that would fix it.
5. Severity: high (wrong or unsafe result), medium (untestable or ambiguous), or low.

List at most 8 problems, most severe first. Then answer in two sentences: is the dependency order as written actually executable, and what is the one thing most likely to stop it?

The plan:
<<<
{{plan}}
>>>
