# Run 20261213T221116Z

Started 2026-12-13T22:11:16Z, finished 2026-12-13T22:11:36Z. Status: finished, 1 expected failure.

S0 plan check: pass (plan-check.txt).

Memory: version 7 before the run, 9 after.

## Watchers

| Watcher | Boards | Status | Read v | Wrote v | Stale writes rejected | Lookups | Claude calls | Seconds |
|---|---|---|---|---|---|---|---|---|
| A | greenhouse:pinterest, greenhouse:figma | committed | 7 | 8 | 0 | 20 | 0 | 4.682 |
| B | lever:spotify, ashby:ramp, lever:no-such-board | committed | 7 | 9 | 1 | 20 | 0 | 14.016 |

Watcher A reached: lookups.

Watcher B: write rejected: version 8 exists (state.v8.json). It re-read the newest version, re-applied only its own changes and wrote once more.

Watcher B reached: lookups.

## Summary (S9)

Claude, 2026-12-13T22:11:31Z: This run had 4 boards checked with 1 boards failed, finding 462 listed, 0 new, 36 gone, 21 not listed, and 90 cannot tell, from which 8 shortlisted were kept. Across 40 lookups made, the claims came out as 25 claims supported, 3 claims unsupported, and 7 claims cannot tell.

## C6 (S10): accepted

| Count | Summary says | Recomputed | Match |
|---|---|---|---|
| boards_checked | 4 | 4 | yes |
| boards_failed | 1 | 1 | yes |
| lookups_made | 40 | 40 | yes |
| new | 0 | 0 | yes |
| listed | 462 | 462 | yes |
| gone | 36 | 36 | yes |
| not_listed | 21 | 21 | yes |
| cannot_tell | 90 | 90 | yes |
| shortlisted | 8 | 8 | yes |
| claims_supported | 25 | 25 | yes |
| claims_unsupported | 3 | 3 | yes |
| claims_cannot_tell | 7 | 7 | yes |


The watchers' own reported counts match the recomputed counts.

## PLANTED check (S11)

PLANTED: listed changed from 462 to 99 by agent4/summary.py; not a Claude answer
C6 on the PLANTED copy: rejected.
- listed: the summary says 99, recomputed from the trace and memory 462
- the paragraph says 99 listed, recomputed 462
