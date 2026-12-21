# Run 2026-11-29-r5-replay-amended

- Label: replay of R1's saved 2026-11-29 responses under the post-run amendment; sandbox copy of memory v2; per-job checks from R1's saved results only
- Mode: replay
- Exit: **incomplete**
- Exit reason: deferred checks: 34 unchecked
- Constructed postings: none
- Report withheld by P10: False
- Memory version: 2 -> 4

## Boards

| worker | board | HTTP | outcome | count |
|---|---|---|---|---|
| W-GH | greenhouse:faire | 200 | parsed | 71 |
| W-GH | greenhouse:instacart | 200 | parsed | 97 |
| W-ASHBY | ashby:poshmark | 200 | parsed | 21 |

## Diff

| worker | new | reappeared | gone_from_list |
|---|---|---|---|
| W-GH | 45 | 0 | 37 |
| W-ASHBY | 6 | 0 | 7 |

## P4 per-job checks

| key | HTTP | outcome | reason |
|---|---|---|---|
| greenhouse:faire:8445630002 | 404 | gone |  |
| greenhouse:instacart:7951938 | None | unchecked | unchecked (replay has no live check) |
| greenhouse:faire:8609131002 | 404 | gone |  |
| greenhouse:instacart:8084089 | None | unchecked | unchecked (replay has no live check) |
| greenhouse:faire:8631486002 | 404 | gone |  |
| greenhouse:instacart:8084090 | None | unchecked | unchecked (replay has no live check) |
| greenhouse:faire:8708177002 | None | unchecked | beyond the 6 per-job checks |
| greenhouse:instacart:8084349 | None | unchecked | beyond the 6 per-job checks |
| greenhouse:faire:8754821002 | None | unchecked | beyond the 6 per-job checks |
| greenhouse:instacart:8084350 | None | unchecked | beyond the 6 per-job checks |
| greenhouse:faire:8818108002 | None | unchecked | beyond the 6 per-job checks |
| greenhouse:instacart:8112136 | None | unchecked | beyond the 6 per-job checks |
| greenhouse:faire:8820806002 | None | unchecked | beyond the 6 per-job checks |
| greenhouse:instacart:8112138 | None | unchecked | beyond the 6 per-job checks |
| greenhouse:faire:8821004002 | None | unchecked | beyond the 6 per-job checks |
| greenhouse:instacart:8120469 | None | unchecked | beyond the 6 per-job checks |
| greenhouse:faire:8821336002 | None | unchecked | beyond the 6 per-job checks |
| greenhouse:instacart:8120471 | None | unchecked | beyond the 6 per-job checks |
| greenhouse:faire:8857042002 | None | unchecked | beyond the 6 per-job checks |
| greenhouse:instacart:8214732 | None | unchecked | beyond the 6 per-job checks |
| greenhouse:faire:8868316002 | None | unchecked | beyond the 6 per-job checks |
| greenhouse:instacart:8232310 | None | unchecked | beyond the 6 per-job checks |
| greenhouse:faire:8877587002 | None | unchecked | beyond the 6 per-job checks |
| greenhouse:instacart:8232312 | None | unchecked | beyond the 6 per-job checks |
| greenhouse:faire:8927666002 | None | unchecked | beyond the 6 per-job checks |
| greenhouse:instacart:8233716 | None | unchecked | beyond the 6 per-job checks |
| greenhouse:instacart:8234282 | None | unchecked | beyond the 6 per-job checks |
| greenhouse:instacart:8234552 | None | unchecked | beyond the 6 per-job checks |
| greenhouse:instacart:8237126 | None | unchecked | beyond the 6 per-job checks |
| greenhouse:instacart:8237127 | None | unchecked | beyond the 6 per-job checks |
| greenhouse:instacart:8246054 | None | unchecked | beyond the 6 per-job checks |
| greenhouse:instacart:8282600 | None | unchecked | beyond the 6 per-job checks |
| greenhouse:instacart:8282656 | None | unchecked | beyond the 6 per-job checks |
| greenhouse:instacart:8304487 | None | unchecked | beyond the 6 per-job checks |
| greenhouse:instacart:8337521 | None | unchecked | beyond the 6 per-job checks |
| greenhouse:instacart:8355990 | None | unchecked | beyond the 6 per-job checks |
| greenhouse:instacart:8355992 | None | unchecked | beyond the 6 per-job checks |

## Claims

| key | type | value | verdict | rule |
|---|---|---|---|---|
| greenhouse:faire:8957560002 | new | true | verified | NEW-recount |
| greenhouse:faire:8957560002 | location | "San Francisco, CA" | verified | LOC-substring |
| greenhouse:faire:8957560002 | sponsorship | "offered" | contradicted | SP-benefit-sense |
| greenhouse:faire:8957560002 | pay | {"min": 211000.0, "max": 290500.0, "currency": "USD"} | verified | PAY-reparse |
| ashby:poshmark:b71bc1f1-00ad-4b56-9640-555ba550e315 | new | true | verified | NEW-recount |
| ashby:poshmark:b71bc1f1-00ad-4b56-9640-555ba550e315 | location | "US California (Redwood City) - Office" | verified | LOC-substring |
| ashby:poshmark:b71bc1f1-00ad-4b56-9640-555ba550e315 | remote | "hybrid" | verified | REM-workplaceType |
| ashby:poshmark:b71bc1f1-00ad-4b56-9640-555ba550e315 | sponsorship | "not stated" | verified | SP-absent |
| ashby:poshmark:b71bc1f1-00ad-4b56-9640-555ba550e315 | pay | "not stated" | verified | PAY-absent |

## Commits

- W-GH: committed (expected 2, version 3)
- W-ASHBY: committed (expected 3, version 4)

## Numbers (P6, displayed by P9)

```json
{
  "board": 3,
  "boards_parsed": 3,
  "check": 37,
  "checks_gone": 3,
  "checks_unchecked": 34,
  "claim": 9,
  "claims_contradicted": 1,
  "claims_verified": 8,
  "commit": 2,
  "gone_from_list": 44,
  "new": 51,
  "request": 6,
  "requests_W-ASHBY": 1,
  "requests_W-GH": 5,
  "snapshot": 2
}
```
