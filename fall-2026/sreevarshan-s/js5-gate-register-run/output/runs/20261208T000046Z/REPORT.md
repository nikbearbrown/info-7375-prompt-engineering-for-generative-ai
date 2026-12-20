# Offline run (real clock, production mode)

- Clock (real UTC): `2026-12-08T00:00:46Z`
- Evidence: `inputs/js4/liveness_results.json`, liveness run started `2026-11-30T16:59:42Z`; fresh: **False** (limit 72 h)
- Evaluated 47: propose 0, skip 40, defer 6, escalate 1
- Strict skip rate 85.1% (PASS, threshold 50%)
- Proposal: none (nothing proposed)
- Supervised run: **defer**, reason: no proposal file; written: nothing
- Warnings: nothing proposed

Nothing here is an approval. A posting that is not skipped is not an eligibility claim.

## Reasons

| reason | count |
|---|---|
| `internship` | 3 |
| `keyword_only_role` | 5 |
| `location_mismatch` | 18 |
| `location_unknown` | 1 |
| `senior_role` | 14 |
| `stale_evidence` | 6 |

## Postings not skipped

| board:id | title | outcome | reason | flags |
|---|---|---|---|---|
| stripe:5601879 | Data Scientist | escalate | `location_unknown` | - |
| stripe:8222149 | Data Scientist | defer | `stale_evidence` | - |
| stripe:8346831 | Data Scientist, FX Quantitative Research | defer | `stale_evidence` | - |
| stripe:8224915 | Machine Learning Engineer, Growth Platform | defer | `stale_evidence` | - |
| stripe:8197886 | Machine Learning Engineer, Link | defer | `stale_evidence` | - |
| stripe:8243617 | Machine Learning Engineer, Radar | defer | `stale_evidence` | - |
| stripe:7983456 | Machine Learning Engineer, Radar | defer | `stale_evidence` | - |

## Responsible deferral

The liveness evidence is older than 72 hours, so no posting can be proposed and no approval can be valid. The question for the author: approve a live liveness refresh (`python3 -m js5.refresh_liveness --live`, 47 GET requests to boards-api.greenhouse.io and api.lever.co), then rerun `python3 -m js5.offline_run --liveness <refreshed file>`.
