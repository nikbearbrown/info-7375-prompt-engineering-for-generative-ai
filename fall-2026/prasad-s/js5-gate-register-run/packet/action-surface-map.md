# action-surface-map

Chapter 15: what the workflow can read, propose, write, send or publish, with capability kept apart from authority, and external or irreversible effects flagged. The [data-boundary](data-boundary.md) constrains every row.

| Surface | What | Who can | On whose authority | External or irreversible |
|---|---|---|---|---|
| Read | The boards' public APIs, two hosts over https, exact match | the agent, every run | [GATE.md §5](../GATE.md#5-permission-policy) | external, read-only |
| Read | This folder's files; the sealed list only to drop its ids | the agent | [GATE.md §5](../GATE.md#5-permission-policy); [CONTRACT.md](../CONTRACT.md) | no |
| Propose | One proposal per run with an accepted state write, created in proposals/ after S7 | the agent's step S9 | [APPROVAL.md §1](../APPROVAL.md#1-the-proposal) | no: create-only |
| Write | state/, evidence/ and output/; notes.md by appending | the agent | [GATE.md §5](../GATE.md#5-permission-policy) | no: each state version is a new file |
| Write, with my flag | config.json and CONTRACT.md, one write per --approve | the agent, only with my flag | [GATE.md §5](../GATE.md#5-permission-policy) | no |
| Approve | approvals.tsv and proposals/approved/ | tools/approve.py, run by me, never the agent | [APPROVAL.md §3](../APPROVAL.md#3-the-approval-predicate) | append-only |
| Score | score_posting only, read-only | the MCP server | [CONTRACT.md v0.19](../CONTRACT.md#v019--2026-12-05-js5-before-the-gate-build) | no |
| Send | Nothing: no email, message, application or form | no one | [REGISTER.md §3](../REGISTER.md#3-never) | — |
| Publish | Nothing by the agent; I publish the repository with git push | me | [REGISTER.md §2](../REGISTER.md#2-owners) | external and irreversible: the history keeps what is pushed ([REGISTER.md §6](../REGISTER.md#6-what-this-register-does-not-do)) |

Capability is not authority: the agent can write files, but only I can approve, and only the approval command writes the record. The [gates](gates.md) hold that line.

## Changelog
- **v1 — 2026-12-08.** Drafted by Claude (Claude.ai) in the review chat at my request, from the record it links; every link is checked by tools/check_claims.py; the decisions are mine.
