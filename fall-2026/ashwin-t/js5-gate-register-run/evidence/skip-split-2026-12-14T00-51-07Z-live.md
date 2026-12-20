# Filter skips and gate skips: run `2026-12-14T00-51-07Z-live`

Written by `python3 -m agent5 skip-split` from the saved run (offline).

| Stage | Evaluated | Skipped | Kept / approvable |
|---|---:|---:|---:|
| Filter (JS3 v1.1, inherited) | 177 | 176 | 1 |
| Gate (JS5), on the kept postings | 1 | 0 | 0 |
| **Both** | 177 | **176 (99.4%)** | |

Filter skips by first reason:

- title has no qualifying role phrase: 153
- title contains excluded seniority term: 20
- title level: 3

Gate sweep: the gate's content rules on every posting, as if the filter had kept it:

- refuse: explicit sponsorship restriction (F3): 0 (of which the filter kept 0)
- defer: conflicting location fields (R5): 0 (of which the filter kept 0)

Not swept: liveness (one live request per posting; the run rechecked only kept postings).
