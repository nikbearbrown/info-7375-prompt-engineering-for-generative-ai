You are reviewing a plan before it runs. You did not write it. Do not rewrite it, praise it or summarize it: find what is wrong.

The plan is `js4-plan-evidence-memory/PLAN.md` (version 0.1). It is a student's job-search agent plan for INFO 7375 Job-Search Agent 4. The assignment requires:
- steps with inputs, outputs and permissions;
- an acyclic dependency graph, and an answer to "is this order actually executable?" (acyclic is not the same as runnable);
- evidence on every edge, as a condition a stranger could test;
- stop conditions and refusal paths, where a failed check is not an identical retry;
- budgets, and who can change them;
- one counterexample found in review that changes the plan.

You may read files under this directory, read-only. Useful ones:
- `js3-filter-tool-score/runs/2026-11-26T02-20-27Z-content/raw/`: the real saved board responses the plan replays as day 1. They are large, so use Grep, not Read.
- `js3-filter-tool-score/runs/2026-11-26T02-20-27Z-content/trace.jsonl`
- `js3-filter-tool-score/src/jsa/` (the JS2 loop, policy and network code the plan reuses)
- `js3-filter-tool-score/config/filter-v0.2.json`

Report:
1. **Counterexamples.** For each: a concrete input or situation (a posting, a sequence of events, a file state) under which the plan, as written, does the wrong thing, cannot run, or reports something false. Name the step or edge, say what goes wrong, and say what evidence in the files supports it. Rank them by consequence.
2. **Edges whose conditions a stranger could not test as written**, and why.
3. **Anything claimed as "runnable" that is not**, given the real files.

Be specific and short. If you are unsure whether something is true, say so and say what would settle it. Do not invent file contents: quote what you read.
