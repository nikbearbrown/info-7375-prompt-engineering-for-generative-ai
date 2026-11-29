# Run 2026-11-29-r6-live

- Label: LIVE, after the amendment
- Mode: live
- Exit: **incomplete**
- Exit reason: deferred checks: 25 unchecked
- Constructed postings: none
- Report withheld by P10: False
- Memory version: 4 -> 6

## Boards

| worker | board | HTTP | outcome | count |
|---|---|---|---|---|
| W-GH | greenhouse:faire | 200 | parsed | 71 |
| W-GH | greenhouse:instacart | 200 | parsed | 97 |
| W-ASHBY | ashby:poshmark | 200 | parsed | 21 |

## Diff

| worker | new | reappeared | gone_from_list |
|---|---|---|---|
| W-GH | 0 | 0 | 31 |
| W-ASHBY | 0 | 0 | 0 |

## P4 per-job checks

| key | HTTP | outcome | reason |
|---|---|---|---|
| greenhouse:faire:8820806002 | 404 | gone |  |
| greenhouse:instacart:7951938 | 404 | gone |  |
| greenhouse:faire:8821004002 | 404 | gone |  |
| greenhouse:instacart:8084089 | 404 | gone |  |
| greenhouse:faire:8821336002 | 404 | gone |  |
| greenhouse:instacart:8084090 | 404 | gone |  |
| greenhouse:faire:8857042002 | None | unchecked | beyond the 6 per-job checks |
| greenhouse:instacart:8084349 | None | unchecked | beyond the 6 per-job checks |
| greenhouse:faire:8868316002 | None | unchecked | beyond the 6 per-job checks |
| greenhouse:instacart:8084350 | None | unchecked | beyond the 6 per-job checks |
| greenhouse:faire:8877587002 | None | unchecked | beyond the 6 per-job checks |
| greenhouse:instacart:8112136 | None | unchecked | beyond the 6 per-job checks |
| greenhouse:faire:8927666002 | None | unchecked | beyond the 6 per-job checks |
| greenhouse:instacart:8112138 | None | unchecked | beyond the 6 per-job checks |
| greenhouse:instacart:8120469 | None | unchecked | beyond the 6 per-job checks |
| greenhouse:instacart:8120471 | None | unchecked | beyond the 6 per-job checks |
| greenhouse:instacart:8214732 | None | unchecked | beyond the 6 per-job checks |
| greenhouse:instacart:8232310 | None | unchecked | beyond the 6 per-job checks |
| greenhouse:instacart:8232312 | None | unchecked | beyond the 6 per-job checks |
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

## Commits

- W-GH: committed (expected 4, version 5)
- W-ASHBY: committed (expected 5, version 6)

## Numbers (P6, displayed by P9)

```json
{
  "board": 3,
  "boards_parsed": 3,
  "check": 31,
  "checks_gone": 6,
  "checks_unchecked": 25,
  "commit": 2,
  "gone_from_list": 31,
  "request": 9,
  "requests_W-ASHBY": 1,
  "requests_W-GH": 8,
  "snapshot": 2
}
```
