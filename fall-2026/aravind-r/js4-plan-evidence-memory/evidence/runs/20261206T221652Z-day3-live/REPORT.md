# Run report: 20261206T221652Z-day3-live

Status: finished. Every count below was recomputed from the trace and matched (summary-check ok).

| Count | Value |
|---|---|
| listed | 860 |
| added | 0 |
| removed | 0 |
| live_checked | 4 |
| gone | 0 |
| claims_total | 6 |
| claims_supported | 6 |

Mode: **live**. Status: finished. Exit code: 0.

## Boards

| Board | Listing | Method | HTTP | Postings | fetched_at | sha256 |
|---|---|---|---|---|---|---|
| gh-stripe | ok | api | 200 | 750 | 2026-12-06T22:16:52.872Z | bdfd475ca3a6 |
| lv-spotify | ok | api | 200 | 110 | 2026-12-06T22:16:53.358Z | 1cde996ea2bb |

## Diff against memory

| Board | Added | Removed | Kept |
|---|---|---|---|
| gh-stripe | 0 | 0 | 750 |
| lv-spotify | 0 | 0 | 110 |

## Liveness (single-posting endpoint)

| Posting | Status | HTTP | Reason |
|---|---|---|---|
| gh-stripe:7586413 | live | 200 |  |
| gh-stripe:7983856 | live | 200 |  |
| gh-stripe:7984866 | live | 200 |  |
| gh-stripe:8186541 | live | 200 |  |

## Claims and verdicts

claude calls: 6 (gh-stripe:7586413 ok; gh-stripe:7983856 ok; gh-stripe:7984866 ok; gh-stripe:8186541 ok; gh-stripe:8204227 ok; gh-stripe:8435342 ok)

| Claim | Method | Verdict | Check |
|---|---|---|---|
| gh-stripe:7586413:location | model | supported | location-structured |
| gh-stripe:7983856:location | model | supported | location-structured |
| gh-stripe:7984866:location | model | supported | location-structured |
| gh-stripe:8186541:location | model | supported | location-structured |
| gh-stripe:8204227:location | model | supported | location-structured |
| gh-stripe:8435342:location | model | supported | location-structured |

## instruction_like_text

None found.

## Edges

14 edge checks, 0 failed.

