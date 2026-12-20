You are reviewing a plan for one run of a job-search agent, before the run happens. Be a hard, specific reviewer. The plan's author must verify each of your criticisms, so make each one checkable.

The assignment requires the plan to contain: the steps with inputs, outputs and permissions; dependencies as a graph with no cycles, and an honest answer to "is this order actually executable?" (acyclic is not the same as runnable); evidence on every edge, as a condition a stranger could test; stop conditions and refusal paths (a failed check is not an identical retry); budgets and who can change them; and one counterexample found in review that changes the plan.

Find, in priority order:
1. At least one concrete COUNTEREXAMPLE: a specific situation (with concrete values) in which following this plan exactly produces a wrong report, a wrong memory write, an unrunnable order, or a check that cannot fail when it should.
2. Edge conditions that a stranger could NOT actually test as written, or that test the wrong thing.
3. Places where a "check" is not independent of what produced the claim (it would fail in the same way).
4. Anything in the stop/refusal paths that is really an identical retry, or a silent failure.

Reply with exactly one JSON object and nothing else (no prose, no code fences):
{"criticisms": [{"id": "R1", "section": "<plan section>", "kind": "counterexample|untestable_edge|not_independent|silent_failure|other", "claim": "<what is wrong, one or two sentences>", "concrete_case": "<specific values or situation>", "suggested_change": "<the smallest change that fixes it>"}]}
Give between 3 and 8 criticisms, most important first.

PLAN.md:
<<<PLAN
{{PLAN}}
PLAN>>>

PREMORTEM.md:
<<<PREMORTEM
{{PREMORTEM}}
PREMORTEM>>>
