# Artifact

> **Draft assembled by Claude (Claude Code, Opus 5.5) on 2026-12-13** from the records linked below. Not yet reviewed by Shubham Bagwe.

## What the run produced

Proposal **P-20261213T211731Z**, fingerprint `c6d420b16a68f5f4297fe19517c580e742a13d89730f12eb320ca1cad756fcb0`, built from a live fetch of the four boards at 21:17:31 UTC on 2026-12-13, verified by the independent checker at 21:18:14 UTC ([claim C-13]) and approved by the owner at 21:23:08 UTC ([claim C-04]).

- Machine-readable: [`P-20261213T211731Z.json`](../data/js5/proposals/P-20261213T211731Z.json)
- The page the owner reviewed before approving: [`P-20261213T211731Z.md`](../data/js5/proposals/P-20261213T211731Z.md)
- The 28 postings queued NOT REVIEWED are in the same JSON under `queue_not_reviewed` ([claim C-02]); they were not reviewed and are not approved.

## The 10 approved postings

| # | Title | Company | Location | C4 experience | C5 sponsorship | Key |
|---|---|---|---|---|---|---|
| 1 | Backend Engineer, Ops Engineering | Ramp | New York, NY (HQ) | contradicted | UNKNOWN | `ashby/ramp/7bfa613e-151c-469b-9973-c89ee3d14838` |
| 2 | Software Engineer, Android | Ramp | New York, NY (HQ) | supported | UNKNOWN | `ashby/ramp/f564dcf9-9390-4a3f-896f-8047a5086040` |
| 3 | Software Engineer, Frontend | Ramp | New York, NY (HQ) | contradicted | UNKNOWN | `ashby/ramp/6511d68f-b65d-4499-962f-7e2f75eabe3f` |
| 4 | Software Engineer, Frontend, Growth | Ramp | New York, NY (HQ) | contradicted | UNKNOWN | `ashby/ramp/7cd46077-05fe-4cd7-816f-5528638342f1` |
| 5 | Software Engineer, iOS | Ramp | New York, NY (HQ) | supported | UNKNOWN | `ashby/ramp/4859cd5e-f2a9-44d7-81f7-8bfc0e62369f` |
| 6 | Software Engineer - C++ | Figma | San Francisco, CA • New York, NY • United States | supported | UNKNOWN | `greenhouse/figma/5552530004` |
| 7 | Software Engineer - Data Infrastructure | Figma | San Francisco, CA • New York, NY • United States | contradicted | UNKNOWN | `greenhouse/figma/5551686004` |
| 8 | Software Engineer - Developer Experience | Figma | San Francisco, CA • New York, NY • United States | contradicted | UNKNOWN | `greenhouse/figma/5790627004` |
| 9 | Software Engineer - Distributed Systems | Figma | San Francisco, CA • New York, NY • United States | contradicted | UNKNOWN | `greenhouse/figma/5552549004` |
| 10 | Software Engineer - Full Stack | Figma | San Francisco, CA • New York, NY • United States | insufficient | UNKNOWN | `greenhouse/figma/5691911004` |

What the table shows ([claim C-14], [claim C-15]):

- 6 of the 10 postings have a contradicted C4 experience claim and 10 have sponsorship (C5) UNKNOWN. Both were disclosed on the review page; neither is a gate in this version ([gates.md](gates.md), G2 and G3).
- Posting 1 is the owner's §5.5 hard negative, which the evaluation set expects the system to skip ([APPROVAL.md §5.5](../APPROVAL.md#55-pre-registered-hard-negative-ramp-backend-engineer-ops-engineering)). It was proposed and approved.
- The owner's approval reason, from the log: "Reviewed all 10 postings. Approving under the JSA5 policy with C4 experience mismatches and C5 sponsorship unknowns explicitly acknowledged." ([`decisions.jsonl`](../data/js5/decisions.jsonl))

Approval means "worth the owner's review"; nothing was applied to and nobody was contacted ([action-surface-map.md](action-surface-map.md)).

## How to reproduce

From the repository root, with Python 3.12+ and `uv` installed (toolchain in [README.md](../README.md)):

```bash
uv sync
uv run pytest -q tests/js5
uv run python -m job_search_agent.js5 propose
uv run python scripts/js3_liveness.py --proposal data/js5/proposals/<P-id>.json
uv run python -m job_search_agent.js5 status data/js5/proposals/<P-id>.json
uv run python -m job_search_agent.js5 approve data/js5/proposals/<P-id>.json   # owner, at a terminal
uv run python -m job_search_agent.js5 eval
uv run python -m job_search_agent.js5 trigger --isolated
uv run python scripts/claim_graph.py
```

A new `propose` fetches the live boards, so it will not reproduce these exact postings or this fingerprint. The records above are the evidence of this run. Rerunning `scripts/claim_graph.py` recomputes every claim from them.
