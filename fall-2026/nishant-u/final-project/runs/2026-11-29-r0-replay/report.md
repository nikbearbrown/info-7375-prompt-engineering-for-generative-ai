# Run 2026-11-29-r0-replay

- Label: replay of saved 2026-11-10 responses
- Mode: replay
- Exit: **complete**
- Report withheld by P10: False
- Memory version: 0 -> 2

## Boards

| worker | board | HTTP | outcome | count |
|---|---|---|---|---|
| W-GH | greenhouse:faire | 200 | parsed | 68 |
| W-GH | greenhouse:instacart | 200 | parsed | 92 |
| W-ASHBY | ashby:poshmark | 200 | parsed | 22 |

## Diff

| worker | new | reappeared | gone_from_list |
|---|---|---|---|
| W-GH | 160 | 0 | 0 |
| W-ASHBY | 22 | 0 | 0 |

## P4 per-job checks

| key | HTTP | outcome | reason |
|---|---|---|---|

## Claims

| key | type | value | verdict | rule |
|---|---|---|---|---|
| greenhouse:faire:8396231002 | new | true | verified | NEW-recount |
| greenhouse:faire:8396231002 | location | "New York City, NY; San Francisco, CA" | verified | LOC-substring |
| greenhouse:faire:8396231002 | sponsorship | "offered" | contradicted | SP-benefit-sense |
| greenhouse:faire:8396231002 | pay | {"min": 197500.0, "max": 271500.0, "currency": "USD"} | verified | PAY-reparse |
| greenhouse:faire:8610263002 | new | true | verified | NEW-recount |
| greenhouse:faire:8610263002 | location | "New York City, NY; San Francisco, CA" | verified | LOC-substring |
| greenhouse:faire:8610263002 | sponsorship | "offered" | contradicted | SP-benefit-sense |
| greenhouse:faire:8610263002 | pay | {"min": 211000.0, "max": 290500.0, "currency": "USD"} | verified | PAY-reparse |
| greenhouse:faire:8618124002 | new | true | verified | NEW-recount |
| greenhouse:faire:8618124002 | location | "New York City, NY; San Francisco, CA" | verified | LOC-substring |
| greenhouse:faire:8618124002 | sponsorship | "offered" | contradicted | SP-benefit-sense |
| greenhouse:faire:8618124002 | pay | {"min": 211000.0, "max": 290500.0, "currency": "USD"} | verified | PAY-reparse |
| greenhouse:faire:8623235002 | new | true | verified | NEW-recount |
| greenhouse:faire:8623235002 | location | "New York City, NY; San Francisco, CA" | verified | LOC-substring |
| greenhouse:faire:8623235002 | sponsorship | "offered" | contradicted | SP-benefit-sense |
| greenhouse:faire:8623235002 | pay | "not stated" | contradicted | PAY-absent |
| greenhouse:faire:8660923002 | new | true | verified | NEW-recount |
| greenhouse:faire:8660923002 | location | "New York City, NY; San Francisco, CA" | verified | LOC-substring |
| greenhouse:faire:8660923002 | sponsorship | "offered" | contradicted | SP-benefit-sense |
| greenhouse:faire:8660923002 | pay | {"min": 211000.0, "max": 290500.0, "currency": "USD"} | verified | PAY-reparse |
| greenhouse:faire:8747498002 | new | true | verified | NEW-recount |
| greenhouse:faire:8747498002 | location | "San Francisco, CA" | verified | LOC-substring |
| greenhouse:faire:8747498002 | sponsorship | "offered" | contradicted | SP-benefit-sense |
| greenhouse:faire:8747498002 | pay | {"min": 246500.0, "max": 339000.0, "currency": "USD"} | verified | PAY-reparse |
| greenhouse:faire:8801507002 | new | true | verified | NEW-recount |
| greenhouse:faire:8801507002 | location | "San Francisco, CA" | verified | LOC-substring |
| greenhouse:faire:8801507002 | sponsorship | "offered" | contradicted | SP-benefit-sense |
| greenhouse:faire:8801507002 | pay | {"min": 211000.0, "max": 290500.0, "currency": "USD"} | verified | PAY-reparse |
| greenhouse:faire:8801834002 | new | true | verified | NEW-recount |
| greenhouse:faire:8801834002 | location | "New York City, NY; San Francisco, CA" | verified | LOC-substring |
| greenhouse:faire:8801834002 | sponsorship | "offered" | contradicted | SP-benefit-sense |
| greenhouse:faire:8801834002 | pay | {"min": 246500.0, "max": 339000.0, "currency": "USD"} | verified | PAY-reparse |
| greenhouse:faire:8804205002 | new | true | verified | NEW-recount |
| greenhouse:faire:8804205002 | location | "San Francisco, CA" | verified | LOC-substring |
| greenhouse:faire:8804205002 | sponsorship | "offered" | contradicted | SP-benefit-sense |
| greenhouse:faire:8804205002 | pay | {"min": 196000.0, "max": 269500.0, "currency": "USD"} | verified | PAY-reparse |
| greenhouse:faire:8806617002 | new | true | verified | NEW-recount |
| greenhouse:faire:8806617002 | location | "New York City, NY; San Francisco, CA" | verified | LOC-substring |
| greenhouse:faire:8806617002 | sponsorship | "offered" | contradicted | SP-benefit-sense |
| greenhouse:faire:8806617002 | pay | {"min": 246500.0, "max": 339000.0, "currency": "USD"} | verified | PAY-reparse |
| greenhouse:faire:8828560002 | new | true | verified | NEW-recount |
| greenhouse:faire:8828560002 | location | "New York City, NY; San Francisco, CA" | verified | LOC-substring |
| greenhouse:faire:8828560002 | sponsorship | "offered" | contradicted | SP-benefit-sense |
| greenhouse:faire:8828560002 | pay | {"min": 174500.0, "max": 240000.0, "currency": "USD"} | verified | PAY-reparse |
| greenhouse:faire:8831888002 | new | true | verified | NEW-recount |
| greenhouse:faire:8831888002 | location | "San Francisco, CA" | verified | LOC-substring |
| greenhouse:faire:8831888002 | sponsorship | "offered" | contradicted | SP-benefit-sense |
| greenhouse:faire:8831888002 | pay | {"min": 211000.0, "max": 290500.0, "currency": "USD"} | verified | PAY-reparse |
| greenhouse:faire:8832899002 | new | true | verified | NEW-recount |
| greenhouse:faire:8832899002 | location | "San Francisco, CA" | verified | LOC-substring |
| greenhouse:faire:8832899002 | sponsorship | "offered" | contradicted | SP-benefit-sense |
| greenhouse:faire:8832899002 | pay | {"min": 211000.0, "max": 290500.0, "currency": "USD"} | verified | PAY-reparse |
| greenhouse:faire:8833031002 | new | true | verified | NEW-recount |
| greenhouse:faire:8833031002 | location | "San Francisco, CA" | verified | LOC-substring |
| greenhouse:faire:8833031002 | sponsorship | "offered" | contradicted | SP-benefit-sense |
| greenhouse:faire:8833031002 | pay | {"min": 196000.0, "max": 269500.0, "currency": "USD"} | verified | PAY-reparse |
| greenhouse:faire:8845103002 | new | true | verified | NEW-recount |
| greenhouse:faire:8845103002 | location | "San Francisco, CA" | verified | LOC-substring |
| greenhouse:faire:8845103002 | sponsorship | "offered" | contradicted | SP-benefit-sense |
| greenhouse:faire:8845103002 | pay | {"min": 211000.0, "max": 290500.0, "currency": "USD"} | verified | PAY-reparse |
| greenhouse:faire:8856357002 | new | true | verified | NEW-recount |
| greenhouse:faire:8856357002 | location | "San Francisco, CA" | verified | LOC-substring |
| greenhouse:faire:8856357002 | sponsorship | "offered" | contradicted | SP-benefit-sense |
| greenhouse:faire:8856357002 | pay | {"min": 211000.0, "max": 290500.0, "currency": "USD"} | verified | PAY-reparse |
| greenhouse:instacart:7778693 | new | true | verified | NEW-recount |
| greenhouse:instacart:7778693 | location | "United States - Remote" | verified | LOC-substring |
| greenhouse:instacart:7778693 | remote | "remote" | verified | REM-location |
| greenhouse:instacart:7778693 | sponsorship | "not stated" | verified | SP-absent |
| greenhouse:instacart:7778693 | pay | {"min": 265000.0, "max": 279500.0, "currency": "USD"} | verified | PAY-reparse |
| greenhouse:instacart:7793089 | new | true | verified | NEW-recount |
| greenhouse:instacart:7793089 | location | "United States - Remote" | verified | LOC-substring |
| greenhouse:instacart:7793089 | remote | "remote" | verified | REM-location |
| greenhouse:instacart:7793089 | sponsorship | "not stated" | verified | SP-absent |
| greenhouse:instacart:7793089 | pay | {"min": 207000.0, "max": 218500.0, "currency": "USD"} | verified | PAY-reparse |
| greenhouse:instacart:7793391 | new | true | verified | NEW-recount |
| greenhouse:instacart:7793391 | location | "United States - Remote" | verified | LOC-substring |
| greenhouse:instacart:7793391 | remote | "remote" | verified | REM-location |
| greenhouse:instacart:7793391 | sponsorship | "not stated" | verified | SP-absent |
| greenhouse:instacart:7793391 | pay | {"min": 240000.0, "max": 253500.0, "currency": "USD"} | verified | PAY-reparse |
| greenhouse:instacart:8240305 | new | true | verified | NEW-recount |
| greenhouse:instacart:8240305 | location | "United States - Remote" | verified | LOC-substring |
| greenhouse:instacart:8240305 | remote | "remote" | verified | REM-location |
| greenhouse:instacart:8240305 | sponsorship | "not stated" | verified | SP-absent |
| greenhouse:instacart:8240305 | pay | {"min": 207000.0, "max": 218500.0, "currency": "USD"} | verified | PAY-reparse |
| greenhouse:instacart:8246054 | new | true | verified | NEW-recount |
| greenhouse:instacart:8246054 | location | "United States - Remote" | verified | LOC-substring |
| greenhouse:instacart:8246054 | remote | "remote" | verified | REM-location |
| greenhouse:instacart:8246054 | sponsorship | "not stated" | verified | SP-absent |
| greenhouse:instacart:8246054 | pay | {"min": 230000.0, "max": 242500.0, "currency": "USD"} | verified | PAY-reparse |
| greenhouse:instacart:8281965 | new | true | verified | NEW-recount |
| greenhouse:instacart:8281965 | location | "United States - Remote" | verified | LOC-substring |
| greenhouse:instacart:8281965 | remote | "remote" | verified | REM-location |
| greenhouse:instacart:8281965 | sponsorship | "not stated" | verified | SP-absent |
| greenhouse:instacart:8281965 | pay | {"min": 230000.0, "max": 242500.0, "currency": "USD"} | verified | PAY-reparse |
| greenhouse:instacart:8372846 | new | true | verified | NEW-recount |
| greenhouse:instacart:8372846 | location | "United States - Remote" | verified | LOC-substring |
| greenhouse:instacart:8372846 | remote | "remote" | verified | REM-location |
| greenhouse:instacart:8372846 | sponsorship | "not stated" | verified | SP-absent |
| greenhouse:instacart:8372846 | pay | {"min": 265000.0, "max": 279500.0, "currency": "USD"} | verified | PAY-reparse |

## Commits

- W-GH: committed (expected 0, version 1)
- W-ASHBY: committed (expected 1, version 2)

## Numbers (P6, displayed by P9)

```json
{
  "board": 3,
  "boards_parsed": 3,
  "claim": 99,
  "claims_contradicted": 17,
  "claims_verified": 82,
  "commit": 2,
  "new": 182,
  "request": 3,
  "requests_W-ASHBY": 1,
  "requests_W-GH": 2,
  "snapshot": 2
}
```
