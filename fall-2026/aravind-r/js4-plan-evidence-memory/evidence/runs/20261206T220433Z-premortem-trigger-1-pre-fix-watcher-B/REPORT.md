# Run report: 20261206T220433Z-premortem-trigger-1-pre-fix-watcher-B

**SUMMARY WITHHELD.** The summary did not pass its checks, so none of its numbers is reported as fact.

## Why

- E_summary was not evaluated
- verify_summary did not run: there is no summary-vs-trace check

Mode: **live**. Status: error. Exit code: 12.

## Boards

| Board | Listing | Method | HTTP | Postings | fetched_at | sha256 |
|---|---|---|---|---|---|---|
| lv-spotify | ok | api | 200 | 110 | 2026-12-06T22:04:33.320Z | 1cde996ea2bb |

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

9 edge checks, 0 failed.


## Steps that did not run

- summarize: STALE_WRITE
- verify_summary: STALE_WRITE

## Notes

- STALE_WRITE: STALE_WRITE: memory is at version 3, the writer expected 2; nothing written. This run's memory changes were not written; the memory on disk is the other writer's. (Re-read and merge is not built yet: review #7.)
