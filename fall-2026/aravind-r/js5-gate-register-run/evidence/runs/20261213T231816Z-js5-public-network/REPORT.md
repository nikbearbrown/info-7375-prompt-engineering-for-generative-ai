# Run report: 20261213T231816Z-js5-public-network

Status: incomplete. Every count below was recomputed from the trace and matched (summary-check ok).

| Count | Value |
|---|---|
| listed | 730 |
| added | 730 |
| removed | 0 |
| live_checked | 4 |
| gone | 0 |
| claims_total | 6 |
| claims_supported | 6 |

Mode: **live**. Status: incomplete. Exit code: 10.

## Boards

| Board | Listing | Method | HTTP | Postings | fetched_at | sha256 |
|---|---|---|---|---|---|---|
| gh-stripe | ok | api | 200 | 730 | 2026-12-13T23:18:16.337Z | b5e3af441e5a |
| lv-spotify | failed: E_raw_listing failed | api | 200 | 0 | 2026-12-13T23:18:17.039Z | 4f53cda18c2b |

## Diff against memory

| Board | Added | Removed | Kept |
|---|---|---|---|
| gh-stripe | 730 | 0 | 0 |
| lv-spotify | excluded (listing failed) | | |

## Liveness (single-posting endpoint)

| Posting | Status | HTTP | Reason |
|---|---|---|---|
| gh-stripe:7586413 | live | 200 |  |
| gh-stripe:7984866 | live | 200 |  |
| gh-stripe:8186541 | live | 200 |  |
| gh-stripe:8204227 | live | 200 |  |

## Claims and verdicts

claude calls: 0 (none)

| Claim | Method | Verdict | Check |
|---|---|---|---|
| gh-stripe:7586413:location | rule | supported | location-structured |
| gh-stripe:7984866:location | rule | supported | location-structured |
| gh-stripe:8186541:location | rule | supported | location-structured |
| gh-stripe:8204227:location | rule | supported | location-structured |
| gh-stripe:8435342:location | rule | supported | location-structured |
| gh-stripe:8195440:location | rule | supported | location-structured |

## instruction_like_text

None found.

## Edges

13 edge checks, 1 failed.

- FAILED E_raw_listing (fetch_listing[lv-spotify] -> normalize): lever: N >= 1 required, got N = 0

## Steps that did not run

- normalize[lv-spotify]: listing for lv-spotify failed: E_raw_listing failed
- score[lv-spotify]: listing for lv-spotify failed: E_raw_listing failed
- diff[lv-spotify]: listing for lv-spotify failed: E_raw_listing failed
- verify_liveness[lv-spotify]: listing for lv-spotify failed: E_raw_listing failed
