# Run report: 20261206T214714Z-day1-SEEDED

Status: finished. Every count below was recomputed from the trace and matched (summary-check ok).

| Count | Value |
|---|---|
| listed | 861 |
| added | 861 |
| removed | 0 |
| live_checked | 0 |
| gone | 0 |
| claims_total | 6 |
| claims_supported | 6 |

Mode: **SEEDED** (seed 20261110T225032086Z-post-patch-2: saved responses, not fetched by this run). Status: finished. Exit code: 0.

## Boards

| Board | Listing | Method | HTTP | Postings | fetched_at | sha256 |
|---|---|---|---|---|---|---|
| gh-stripe | ok | seeded | - | 776 | 2026-11-10T22:50:32Z | 2133ef0bdeab |
| lv-spotify | ok | seeded | - | 85 | 2026-11-10T22:50:32Z | 8303a53fde8c |

## Diff against memory

| Board | Added | Removed | Kept |
|---|---|---|---|
| gh-stripe | 776 | 0 | 0 |
| lv-spotify | 85 | 0 | 0 |

## Liveness (single-posting endpoint)

No posting was checked in this run.

## Claims and verdicts

claude calls: 0 (none)

| Claim | Method | Verdict | Check |
|---|---|---|---|
| gh-stripe:7586413:location | rule | supported | location-structured |
| gh-stripe:7983856:location | rule | supported | location-structured |
| gh-stripe:8186541:location | rule | supported | location-structured |
| gh-stripe:8204227:location | rule | supported | location-structured |
| gh-stripe:8195440:location | rule | supported | location-structured |
| gh-stripe:8223723:location | rule | supported | location-structured |

## instruction_like_text

None found.

## Edges

14 edge checks, 0 failed.


## Notes

- Liveness was not checked: a SEEDED run sends no request. No posting in this run is confirmed live or gone.
