# Review prompt sent to the subagent, 2026-12-06

Sent by Claude Code at 2026-12-06T21:04:19Z (UTC) as the whole prompt of a fresh general-purpose subagent (description "Independent PLAN.md review"). The subagent's reply is `20261206-claude-subagent-review.md`.

- The text between the `---` lines is the review prompt Aravind sent to Claude Code (`evidence/prompts/02-20261206T210404Z.txt`), drafted by Claude in a claude.ai chat.
- Claude Code added the file list above it and the line "Then do exactly the following task and return only your review text (under 500 words):".

Local path replaced with the repo-relative path for privacy; otherwise verbatim.

The prompt:

```text
Read these files (read-only; do not edit anything, do not run network requests, do not run git commands that change state):

Folder: fall-2026/aravind-r/js4-plan-evidence-memory/
- PLAN.md
- plan.json
- budget.json, config/permissions.json, config/boards.json
- src/plan-check.mjs and src/edges.mjs (the checker and the edge predicates the plan refers to)
- src/policy.mjs (the network policy the plan relies on)
- evidence/plan-check/ (the saved plan-check output)

Then do exactly the following task and return only your review text (under 500 words):

---
You are reviewing a plan for a job-search agent before it runs. Your job is to break it, not improve its prose.

For each criterion below, either name a concrete counterexample (a specific input, ordering, failure, or state where the plan as written does the wrong thing or has no defined behavior) or say "no counterexample found" and what you tried:
1. Executability: is there an input, permission, or tool the stated order does not actually guarantee?
2. Edge evidence: is any edge condition untestable by a stranger, or satisfiable by a bad output?
3. Stop/refusal paths: is there a failure with no defined stop, or one that leads to an identical retry or a silent pass?
4. Budgets: can a run exceed a budget, or can anything other than the human change one?
5. Memory/state: can a failed or partial step leave state that a later step trusts?

Rules: cite the exact field or line in plan.json/PLAN.md for every claim. No suggestions without a counterexample. Rank your counterexamples by how likely they are to occur on a real run. Keep it under 500 words.
---
```
