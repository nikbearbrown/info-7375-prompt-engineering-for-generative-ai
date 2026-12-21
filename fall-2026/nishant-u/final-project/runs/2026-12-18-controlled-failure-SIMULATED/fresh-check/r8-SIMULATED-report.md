# Run 2026-12-18-r8-SIMULATED

- Label: SIMULATED fresh check (controlled-failure recovery)
- Mode: replay
- Exit: **incomplete**
- Exit reason: deferred checks: 57 unchecked
- Constructed postings: none
- Report withheld by P10: False
- Memory version: 8 -> 10

## Boards

| worker | board | HTTP | outcome | count |
|---|---|---|---|---|
| W-GH | greenhouse:faire | 200 | parsed | 71 |
| W-GH | greenhouse:instacart | 200 | parsed | 108 |
| W-ASHBY | ashby:poshmark | 200 | parsed | 27 |

## Diff

| worker | new | reappeared | gone_from_list |
|---|---|---|---|
| W-GH | 0 | 0 | 58 |
| W-ASHBY | 0 | 0 | 0 |

## P4 per-job checks

| key | HTTP | outcome | reason |
|---|---|---|---|
| greenhouse:faire:8691384002 | None | unchecked | unchecked (replay has no live check) |
| greenhouse:instacart:7793089 | 404 | gone |  |
| greenhouse:faire:8691459002 | None | unchecked | unchecked (replay has no live check) |
| greenhouse:instacart:8112136 | None | unchecked | unchecked (replay has no live check) |
| greenhouse:faire:8806617002 | None | unchecked | unchecked (replay has no live check) |
| greenhouse:instacart:8112138 | None | unchecked | unchecked (replay has no live check) |
| greenhouse:faire:8820890002 | None | unchecked | beyond the 6 per-job checks |
| greenhouse:instacart:8120469 | None | unchecked | beyond the 6 per-job checks |
| greenhouse:faire:8829614002 | None | unchecked | beyond the 6 per-job checks |
| greenhouse:instacart:8120471 | None | unchecked | beyond the 6 per-job checks |
| greenhouse:faire:8836851002 | None | unchecked | beyond the 6 per-job checks |
| greenhouse:instacart:8120705 | None | unchecked | beyond the 6 per-job checks |
| greenhouse:faire:8857042002 | None | unchecked | beyond the 6 per-job checks |
| greenhouse:instacart:8155140 | None | unchecked | beyond the 6 per-job checks |
| greenhouse:faire:8860409002 | None | unchecked | beyond the 6 per-job checks |
| greenhouse:instacart:8157774 | None | unchecked | beyond the 6 per-job checks |
| greenhouse:faire:8868316002 | None | unchecked | beyond the 6 per-job checks |
| greenhouse:instacart:8214732 | None | unchecked | beyond the 6 per-job checks |
| greenhouse:faire:8870975002 | None | unchecked | beyond the 6 per-job checks |
| greenhouse:instacart:8232310 | None | unchecked | beyond the 6 per-job checks |
| greenhouse:faire:8872721002 | None | unchecked | beyond the 6 per-job checks |
| greenhouse:instacart:8232312 | None | unchecked | beyond the 6 per-job checks |
| greenhouse:faire:8876236002 | None | unchecked | beyond the 6 per-job checks |
| greenhouse:instacart:8233716 | None | unchecked | beyond the 6 per-job checks |
| greenhouse:faire:8877587002 | None | unchecked | beyond the 6 per-job checks |
| greenhouse:instacart:8234282 | None | unchecked | beyond the 6 per-job checks |
| greenhouse:faire:8881701002 | None | unchecked | beyond the 6 per-job checks |
| greenhouse:instacart:8234552 | None | unchecked | beyond the 6 per-job checks |
| greenhouse:faire:8899853002 | None | unchecked | beyond the 6 per-job checks |
| greenhouse:instacart:8234578 | None | unchecked | beyond the 6 per-job checks |
| greenhouse:faire:8922579002 | None | unchecked | beyond the 6 per-job checks |
| greenhouse:instacart:8237126 | None | unchecked | beyond the 6 per-job checks |
| greenhouse:faire:8927666002 | None | unchecked | beyond the 6 per-job checks |
| greenhouse:instacart:8237127 | None | unchecked | beyond the 6 per-job checks |
| greenhouse:faire:8963694002 | None | unchecked | beyond the 6 per-job checks |
| greenhouse:instacart:8237393 | None | unchecked | beyond the 6 per-job checks |
| greenhouse:instacart:8240723 | None | unchecked | beyond the 6 per-job checks |
| greenhouse:instacart:8246054 | None | unchecked | beyond the 6 per-job checks |
| greenhouse:instacart:8250324 | None | unchecked | beyond the 6 per-job checks |
| greenhouse:instacart:8257641 | None | unchecked | beyond the 6 per-job checks |
| greenhouse:instacart:8263109 | None | unchecked | beyond the 6 per-job checks |
| greenhouse:instacart:8263161 | None | unchecked | beyond the 6 per-job checks |
| greenhouse:instacart:8275403 | None | unchecked | beyond the 6 per-job checks |
| greenhouse:instacart:8281965 | None | unchecked | beyond the 6 per-job checks |
| greenhouse:instacart:8282600 | None | unchecked | beyond the 6 per-job checks |
| greenhouse:instacart:8282656 | None | unchecked | beyond the 6 per-job checks |
| greenhouse:instacart:8292764 | None | unchecked | beyond the 6 per-job checks |
| greenhouse:instacart:8302177 | None | unchecked | beyond the 6 per-job checks |
| greenhouse:instacart:8304487 | None | unchecked | beyond the 6 per-job checks |
| greenhouse:instacart:8336857 | None | unchecked | beyond the 6 per-job checks |
| greenhouse:instacart:8337521 | None | unchecked | beyond the 6 per-job checks |
| greenhouse:instacart:8355990 | None | unchecked | beyond the 6 per-job checks |
| greenhouse:instacart:8355992 | None | unchecked | beyond the 6 per-job checks |
| greenhouse:instacart:8374889 | None | unchecked | beyond the 6 per-job checks |
| greenhouse:instacart:8383331 | None | unchecked | beyond the 6 per-job checks |
| greenhouse:instacart:8383333 | None | unchecked | beyond the 6 per-job checks |
| greenhouse:instacart:8383513 | None | unchecked | beyond the 6 per-job checks |
| greenhouse:instacart:8407307 | None | unchecked | beyond the 6 per-job checks |

## Claims

| key | type | value | verdict | rule |
|---|---|---|---|---|

## Commits

- W-GH: committed (expected 8, version 9)
- W-ASHBY: committed (expected 9, version 10)

## Numbers (P6, displayed by P9)

```json
{
  "board": 3,
  "boards_parsed": 3,
  "check": 58,
  "checks_gone": 1,
  "checks_unchecked": 57,
  "commit": 2,
  "gone_from_list": 58,
  "request": 4,
  "requests_W-ASHBY": 1,
  "requests_W-GH": 3,
  "snapshot": 2
}
```
