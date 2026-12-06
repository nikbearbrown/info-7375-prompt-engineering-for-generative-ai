# 01 · Brief

**What this agent is, for whom, and what it may decide.** Packet index: [00-index](00-index.md).

The agent reads four public job boards (Airbnb and Figma on Greenhouse, Spotify on Lever, Linear on
Ashby). It remembers what it has seen, and proposes a short list of postings that fit a fictional
new-graduate software engineer on F-1 OPT, Aarav Patel. It proposes; a person decides. Nothing it
produces is acted on without Smit's approval of that exact list
([APPROVAL.md](../APPROVAL.md) <!-- says: "exactly what a person approves" --> ).

**How it was built, one layer per assignment:**

| Layer | What it added | Where |
|---|---|---|
| Job-Search Agent 1 | a contract written first; one board watched; a rule and Claude as two judges | [pull request #29](https://github.com/nikbearbrown/info-7375-prompt-engineering-for-generative-ai/pull/29) (not merged into `main`; Smit chose not to push it during this assignment) |
| Job-Search Agent 2 | a bounded loop over several boards, a permission policy enforced in code | [JS2 README](../../js2-loop-tools-diff/README.md) <!-- says: "bounded loop" --> |
| Job-Search Agent 3 | a written filter, a reject audit, a tool server, one change at a time | [JS3 FILTER.md](../../js3-filter-tool-score/FILTER.md) <!-- says: "Version 1.1" --> |
| Job-Search Agent 4 | a reviewed plan, an evidence matrix, versioned memory, two workers | [JS4 PLAN.md](../../js4-plan-evidence-memory/PLAN.md) <!-- says: "counterexample that changed the plan" --> |
| Job-Search Agent 5 | the approval gate, the register, a supervised run | [README](../README.md) <!-- says: "Job-Search Agent 5" --> |

**What it may decide on its own:** whether a posting is refused, deferred or escalated, by written
rules. **What it may never decide:** whether a job is worth applying to, anything about visas, or
whether its own proposal is approved ([REGISTER.md, Never](../REGISTER.md#3-never) <!-- says: "approve its own proposal" --> ).
