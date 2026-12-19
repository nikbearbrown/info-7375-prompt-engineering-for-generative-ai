# SOURCES — what I used, what I wrote, what Claude contributed

## Sources and data

| source | used for | when |
|---|---|---|
| Greenhouse / Ashby / Lever public APIs (stripe, anthropic, openai, notion, palantir) | live collections and fresh liveness listings | 2026-12-13, 19:24–19:40 EST |
| JS4 memory v3 (`inputs/js4-memory-v3.json`, copied; sha256 `37a3d0e5…`) | the "new since Dec 6" baseline | — |
| JS4's saved day-2 run (`../js4-plan-evidence-memory/runs/20261207T033102Z/`) | the stale proposal (controlled failure); the dead rows of the evaluation set | read-only |
| My JS2 `jobwatch2/`, JS3 `filter.py` and `evidence.py`, the persona | copied in | — |
| The JS5 brief (Canvas, and the repo copy `assignments/assignment-js5-…md`) | requirements | 2026-12-13 |
| Claude Code (Claude Opus 5.5) and one Claude subagent (the auditor) | building, running, auditing | 2026-12-13 |

- **Madison** and **the Reallocation Engine** weren't used, except the fictional persona via JS1.
- I didn't open any other student's JS5 folder.
- The chat transcript stays on my machine, per the course privacy rule. I exported it to my own Downloads to review; it's **not** in the repo.

## Who did what

| part | Aditya | Claude Code |
|---|---|---|
| APPROVAL.md | chose the 48 h expiry, the 10-item budget, skipping "won't sponsor" postings, and the stale-shortlist failure; approved the text | drafted it |
| REGISTER.md | approved it as owner | drafted it |
| controlled failure | chose it | wrote the prediction before any code; ran both attempts; recorded attempt 1's miss |
| **shortlist decisions** | **all of them**: v1 (5 approve, 1 defer) and v2 (1 refuse, 1 defer, 4 escalate) | recorded them verbatim (by item number) |
| audit | **predicted the findings; judged all 10 findings; wrote the reasons for the 2 false positives** | ran the independent subagent; implemented gate v2 test-first; drafted the Gap Account |
| the decision and transfer reflection | **wrote them** | transcribed them verbatim |
| code, tests, packet, claims, link check | — | wrote all of them |

## Accepted, changed, rejected

- **Accepted:** the gate design, and the audit's findings 1–6, 8 and 10.
- **Rejected as false positives:** findings 7 and 9, with Aditya's reasons recorded. Finding 7's doc/code mismatch was still fixed, at Aditya's request.
- **Changed after the audit:** the gate (v2) and the evaluation set (v2). The v1 approval was reopened, and the recovery ran under v2.
