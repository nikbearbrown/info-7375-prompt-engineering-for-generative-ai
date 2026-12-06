# Run report: 20261206T214834Z-stale-write-SIMULATED-SEEDED

**SUMMARY WITHHELD.** The summary did not pass its checks, so none of its numbers is reported as fact.

## Why

- E_summary was not evaluated
- verify_summary did not run: there is no summary-vs-trace check

Mode: **SEEDED** (seed 20261110T225032086Z-post-patch-2: saved responses, not fetched by this run). Status: error. Exit code: 12.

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

11 edge checks, 0 failed.


## Steps that did not run

- summarize: STALE_WRITE
- verify_summary: STALE_WRITE

## Notes

- Liveness was not checked: a SEEDED run sends no request. No posting in this run is confirmed live or gone.
- STALE_WRITE: STALE_WRITE: memory is at version 1, the writer expected 0; nothing written. This run's memory changes were not written; the memory on disk is the other writer's. (Re-read and merge is not built yet: review #7.)
