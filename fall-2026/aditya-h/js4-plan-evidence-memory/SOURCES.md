# SOURCES — what I used, what I wrote, what Claude contributed

## Sources and data

| source | used for | when |
|---|---|---|
| Greenhouse, Ashby and Lever public job-board APIs (stripe, anthropic, openai, notion, palantir) | day-2 live collection | 2026-12-06 22:31 EST (`runs/20261207T033102Z/`) |
| My JS3 saved collection `../js3-filter-tool-score/runs/20261201T003105Z-daac8f/` (fetched live 2026-11-30 19:31 EST) | day 1, **replayed read-only** after 6 sha256 checks against the 2026-11-30 git versions | — |
| My JS2 `jobwatch2/` (collector, policy, normalization) and JS3 `filter.py`, `evidence.py`, persona | copied into this folder | — |
| Lectern (`fall-2026/nik-bear-brown/lectern/`) | reference only: the seen-set / delta idea. No code copied. | — |
| Claude Code CLI (`claude -p`), `claude-sonnet-5-5` | S6 extraction (4 calls in failed run 1, 7 in run 2) and the injection demo (1 call): **12 calls**, 2026-12-06/07 UTC; the plan review and a TA-style review (Claude Code subagents) | 2026-12-06 |
| The JS4 brief (Canvas, and the repo copy `assignments/assignment-js4-…md`) | requirements | 2026-12-06 |

- I didn't open any other student's JS4 folder.
- The chat transcript stays on my machine, per the course privacy rule. My decisions are recorded in the files and commits named below.

## Who did what

| part | Aditya | Claude Code |
|---|---|---|
| **PLAN.md** | chose the reviewer (Claude as first reviewer), the day-1 source, the worker split and Claude extraction; **accepted the 11 review criticisms** | drafted v1; ran an independent reviewer subagent; checked its factual claims (id types, file hashes); wrote v2 and the reopened-decisions log |
| PREMORTEM.md | let the drafted prediction stand (no edits) | **drafted the prediction** and committed it before any code |
| code and tests | — | wrote everything; tests committed before the implementation; for later fixes the new tests failed in the session first (they share commits with the fixes) |
| live runs, demos, re-checks | — | ran them |
| write-ups | reviews them, writes FRICTIONAL Part 2, signs or withholds | drafted them |

## Accepted, changed, rejected

- **Accepted:** all 11 review criticisms (PLAN.md §8), and the implementation.
- **Changed after measuring:**
  - the sponsorship lookup (v2), because of the "sponsored labeling" false friend;
  - the not-stated lookup (v3), because of injected text;
  - the agent's stop logic, after live run 1 hung;
  - after the TA review: checks v4 (the location field for remote; negated sponsor), and `recount.py` as an independent recount, also wired into S7.
- **Rejected:** none of the review's points.
