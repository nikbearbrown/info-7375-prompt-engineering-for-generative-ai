# Roadmap — Waypoint final project (due Sun 2026-12-20, 11:59 pm ET)

## Executive summary
This is the 13-day work plan for building Waypoint as a full web app and proving it works. It maps the
professor's film feedback and the grading rubric to concrete pieces. Because the scope is large, the
order is strict: a thin end-to-end version first, then the evidence the rubric grades, then deployment.
If time runs short, the cut line is marked, and evidence is never cut for features.

## Professor feedback → build → proof
| Feedback | Build | Proof |
|---|---|---|
| Original vs revised itinerary, structured diff | `backend/waypoint/diff.py` + diff view in UI | saved diff for "make day 2 more relaxed" |
| Dated source for a price and an opening time | every fact carries `source` + `retrieved_on` | one real dated lookup each in `evidence/raw` |
| Exact budget arithmetic, units, scope | `backend/waypoint/budget.py` (USD, whole trip, all travelers, exclusions listed) | line-item sum in UI + test |
| Immutable days and shared constraints survive edit | validator: other days identical, budget + fixed constraints hold | test + eval case |
| Missing-data / rate-limit case | tool error → "price unavailable", never invented | failure case + controlled failure |
| Compare with a one-shot planner | `backend/waypoint/baseline.py` (one Claude call, no tools) | eval table |
| **Acceptance:** only day 2 changes; budget + fixed-day constraints hold; missing prices visible | `backend/tests/test_acceptance.py` | written by Smit BEFORE implementation |

## Rubric → where
| Rubric item | Where |
|---|---|
| Loop + budget, tools + permission policy, state, stop condition, gate | backend + mcp + frontend gate |
| Runs from a fresh clone + tests | README; offline fixture mode; docker-compose for Postgres |
| Held-out set sealed before tuning, ≥5 failure cases, honest limits | `eval/dev`, `eval/heldout`, `eval/failures` |
| Controlled failure: predicted, triggered, caught, recovered | `packet/pre-mortem.md` → `packet/audit-note.md` |
| Ten linked documents | `packet/` |
| Demo ≤ 5 min + SHA-256; stranger run | `DEMO.md`, `STRANGER-RUN.md` |

## Schedule
| Dates | Do | Owner |
|---|---|---|
| Dec 7 | Six pre-build docs (brief → pre-mortem). Acceptance tests. Seal held-out trips. Get API keys, test each API once for Boston→LA | **Smit** |
| Dec 8–9 | Thin end to end: FastAPI + single agent + fixture tools + validator + budget + diff; Next.js form + itinerary page | Claude builds, Smit reviews |
| Dec 10–11 | Multi-agent orchestrator; transport + places MCP servers; context server; Postgres cache | Claude builds, Smit reviews |
| Dec 12 | Chat edit + gate UI (diff, approve/refuse/defer bound to SHA-256); map; before-you-go panel | both |
| Dec 13 | Eval runner, one-shot baseline, 5+ failure cases; run dev set | both |
| Dec 14 | Controlled failure on purpose + recovery; run held-out once | Smit |
| — **cut line**: if behind on Dec 14, skip AWS and ship local docker-compose; log it | | |
| Dec 15 | AWS deploy + GitHub Actions CI | both |
| Dec 16 | Claude read-only review → audit note, Gap Account, sign-off; stranger run | Smit + classmate |
| Dec 17–18 | Demo recording, SHA-256, transfer reflection decision | Smit |
| Dec 19 | Copy to course repo `fall-2026/smit-p/final-project/`, zip, commit hash into Canvas | Smit |
| Dec 20 | Buffer | |

## Stretch (only after Dec 15 is done)
Road-trip route split, preference memory, calendar export / share link, accounts + saved trip history.

## Risks
| Risk | Fallback |
|---|---|
| Flight API test data unrealistic | label fares as estimates; fixtures for eval |
| Rate limits / cost | Postgres cache; demo on cached data, labeled |
| MCP or AWS eats the schedule | plain function calling first; cut line above |
| Stranger can't run it (keys, Postgres) | offline fixture mode + docker-compose |
