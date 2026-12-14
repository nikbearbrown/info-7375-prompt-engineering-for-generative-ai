# Run report: 20261206T222256Z-day3b-live-EVIDENCE-TARGETS

Status: finished. Every count below was recomputed from the trace and matched (summary-check ok).

| Count | Value |
|---|---|
| listed | 860 |
| added | 0 |
| removed | 0 |
| live_checked | 4 |
| gone | 0 |
| claims_total | 8 |
| claims_supported | 7 |

Mode: **live + EVIDENCE-TARGETS**. Status: finished. Exit code: 0.

## Boards

| Board | Listing | Method | HTTP | Postings | fetched_at | sha256 |
|---|---|---|---|---|---|---|
| gh-stripe | ok | api | 200 | 750 | 2026-12-06T22:22:56.221Z | bdfd475ca3a6 |
| lv-spotify | ok | api | 200 | 110 | 2026-12-06T22:22:56.702Z | 1cde996ea2bb |

## Diff against memory

| Board | Added | Removed | Kept |
|---|---|---|---|
| gh-stripe | 0 | 0 | 750 |
| lv-spotify | 0 | 0 | 110 |

## Liveness (single-posting endpoint)

| Posting | Status | HTTP | Reason |
|---|---|---|---|
| gh-stripe:7939868 | live | 200 |  |
| gh-stripe:8029043 | live | 200 |  |
| gh-stripe:8029128 | live | 200 |  |
| gh-stripe:7461966 | live | 200 |  |

## Claims and verdicts

claude calls: 6 (gh-stripe:7939868 ok; gh-stripe:8029043 ok; gh-stripe:8029128 ok; gh-stripe:7461966 ok; gh-stripe:7793636 ok; gh-stripe:7981587 ok)

| Claim | Method | Verdict | Check |
|---|---|---|---|
| gh-stripe:7939868:location | model | supported | location-structured |
| gh-stripe:8029043:location | model | supported | location-structured |
| gh-stripe:8029128:location | model | supported | location-structured |
| gh-stripe:7461966:location | model | supported | location-structured |
| gh-stripe:7793636:location | model | supported | location-structured |
| gh-stripe:7981587:location | model | supported | location-structured |
| gh-stripe:7981587:remote | model | unsupported | remote-structured |
| gh-stripe:7981587:sponsorship | model | supported | quote-grounding |

## instruction_like_text

None found.

## Edges

14 edge checks, 0 failed.

