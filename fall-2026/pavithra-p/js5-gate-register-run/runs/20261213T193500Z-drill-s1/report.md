# Run 20261213T193500Z-drill-s1

Started 2026-12-13T19:31:22Z, finished 2026-12-13T19:31:23Z. Status: finished, 1 expected failure.

REPLAY: the board lists were read from the saved run drills/s1/replay, not the network.

No Claude calls in this run (--no-claude).

S0 plan check: pass (plan-check.txt).

Memory: version 1 before the run, 3 after.

## Watchers

| Watcher | Boards | Status | Read v | Wrote v | Stale writes rejected | Lookups | Claude calls | Seconds |
|---|---|---|---|---|---|---|---|---|
| A | greenhouse:pinterest, greenhouse:figma | committed | 1 | 3 | 1 | 0 | 0 | 0.701 |
| B | lever:spotify, ashby:ramp, lever:no-such-board | committed | 1 | 2 | 0 | 0 | 0 | 0.504 |

Watcher A: write rejected: version 2 exists (state.v2.json). It re-read the newest version, re-applied only its own changes and wrote once more.

## Summary (S9)

No summary: not asked: run with --no-claude

## C6 (S10): not run: no summary


- not asked: run with --no-claude

The watchers' own reported counts match the recomputed counts.

## PLANTED check (S11)

PLANTED: listed changed from 589 to 99 by agent4/summary.py; not a Claude answer
C6 on the PLANTED copy: rejected.
- listed: the summary says 99, recomputed from the trace and memory 589
- the paragraph says 99 listed, recomputed 589
