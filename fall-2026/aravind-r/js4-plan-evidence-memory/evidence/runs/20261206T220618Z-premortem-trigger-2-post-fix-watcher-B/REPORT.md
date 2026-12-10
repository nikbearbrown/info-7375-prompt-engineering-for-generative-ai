# Run report: 20261206T220618Z-premortem-trigger-2-post-fix-watcher-B

Status: finished. Every count below was recomputed from the trace and matched (summary-check ok).

| Count | Value |
|---|---|
| listed | 110 |
| added | 0 |
| removed | 0 |
| live_checked | 0 |
| gone | 0 |
| claims_total | 0 |
| claims_supported | 0 |

Mode: **live**. Status: finished. Exit code: 0.

## Boards

| Board | Listing | Method | HTTP | Postings | fetched_at | sha256 |
|---|---|---|---|---|---|---|
| lv-spotify | ok | api | 200 | 110 | 2026-12-06T22:06:18.725Z | 1cde996ea2bb |

## Diff against memory

| Board | Added | Removed | Kept |
|---|---|---|---|
| lv-spotify | 0 | 0 | 110 |

## Liveness (single-posting endpoint)

No posting was checked in this run.

## Claims and verdicts

claude calls: 0 (none)

No claims were verified in this run.

## instruction_like_text

None found.

## Edges

12 edge checks, 0 failed.


## Notes

- STALE_WRITE: memory moved from v3 to v4 (written by 20261206T220619Z-premortem-trigger-2-post-fix-watcher-A) after this run read it. The run re-read v4, re-applied its own results onto it, and tried the compare-and-swap once more.
