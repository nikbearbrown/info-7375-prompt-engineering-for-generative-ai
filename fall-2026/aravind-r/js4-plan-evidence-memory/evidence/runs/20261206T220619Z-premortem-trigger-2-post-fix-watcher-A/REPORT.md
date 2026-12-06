# Run report: 20261206T220619Z-premortem-trigger-2-post-fix-watcher-A

Status: finished. Every count below was recomputed from the trace and matched (summary-check ok).

| Count | Value |
|---|---|
| listed | 750 |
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
| gh-stripe | ok | api | 200 | 750 | 2026-12-06T22:06:19.753Z | bdfd475ca3a6 |

## Diff against memory

| Board | Added | Removed | Kept |
|---|---|---|---|
| gh-stripe | 0 | 0 | 750 |

## Liveness (single-posting endpoint)

| Posting | Status | HTTP | Reason |
|---|---|---|---|
| gh-stripe:7586413 | live | 200 |  |
| gh-stripe:7983856 | live | 200 |  |
| gh-stripe:7984866 | live | 200 |  |
| gh-stripe:8186541 | live | 200 |  |

## Claims and verdicts

claude calls: 0 (none)

| Claim | Method | Verdict | Check |
|---|---|---|---|
| gh-stripe:7586413:location | rule | supported | location-structured |
| gh-stripe:7983856:location | rule | supported | location-structured |
| gh-stripe:7984866:location | rule | supported | location-structured |
| gh-stripe:8186541:location | rule | supported | location-structured |
| gh-stripe:8204227:location | rule | supported | location-structured |
| gh-stripe:8435342:location | rule | supported | location-structured |

## instruction_like_text

None found.

## Edges

12 edge checks, 0 failed.

