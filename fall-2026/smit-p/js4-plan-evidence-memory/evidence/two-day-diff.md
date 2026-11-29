# Two-day diff

Day 1: memory **v2**, written 2026-11-28T22:09:48.129+00:00 by GH in run `replay-20261114` (a replay of the saved 2026-11-14 live responses).  
Day 2: memory **v4**, written 2026-11-28T22:10:22.226+00:00 by LA in run `live-20261128` (live).

| board | listed day 1 | listed day 2 | new | gone (404 + board 200) | missing, not checked (budget) | missing, cannot verify |
|---|---|---|---|---|---|---|
| airbnb | 214 | 200 | 37 | 20 | 31 | 0 |
| figma | 139 | 140 | 15 | 0 | 14 | 0 |
| linear | 33 | 30 | 0 | 0 | 3 | 0 |
| spotify | 87 | 98 | 27 | 16 | 0 | 0 |

## Fresh is not true: one posting

**airbnb · 7417293 · «Support Specialist, Safety»**

| when | what memory said | where it came from |
|---|---|---|
| day 1 (v2) | status **listed** | board list `https://boards-api.greenhouse.io/v1/boards/airbnb/jobs?content=true`, fetched 2026-11-14T23:59:05+00:00, raw sha256 `ea98a81070f52d7f…`, run `replay-20261114` |
| day 2 (v4) | status **gone** | absent from the board list fetched 2026-11-28T22:10:00+00:00; single-posting lookup `https://boards-api.greenhouse.io/v1/boards/airbnb/jobs/7417293` → HTTP 404 at 2026-11-28T22:10:01+00:00 |

Until day 2, memory said this job was open. Nothing in memory was stale by its own clock: it was the latest thing the agent had seen. Fresh means recently written. It does not mean true.

All 36 postings marked gone on day 2 have the same evidence (check C4). The postings counted as "missing, not checked" are the honest opposite: memory knows they left the board list, but no lookup proved they are gone, so they are not called gone.
