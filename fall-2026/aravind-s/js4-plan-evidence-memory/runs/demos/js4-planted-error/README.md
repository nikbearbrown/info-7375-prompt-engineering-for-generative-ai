# Staged: the planted error (99 in the claim, the trace says otherwise), refused

Made by `python3 tools/js4_demos.py planted-error` on 2026-11-25T10:49:27Z, in this folder only: `state/` started as byte-for-byte copies of the live memory, and `runs/` holds the saved run `2026-11-20T114036Z` and the runs below. The live `state/` was not read for writing and is unchanged.

A mutant copy of the code (`mutant.patch`: the summary's count of new postings is fixed at 99) replays the saved answers of `2026-11-20T114036Z` as watcher W2, in a copy of the memory. The independent checker, unchanged, recounts from the saved answers and the memory version read.

| Board | New in the trace (S3's diff line) | New in the summary's claim |
|---|---:|---:|
| greenhouse-verkada | 0 | 99 |
| lever-palantir | 0 | 99 |

Exit: refused-evidence (code 5). Reasons: 2 blocking claim(s) failed and 0 could not be checked; greenhouse-no-such-board-js2-test unverified: the board answered HTTP 404, not 200

The checker's failed blocking claims (`run/evidence.json`):

- counts.new on greenhouse-verkada: claimed 99, found 0. the summary says 99, but 0 ids in the answer are not seen in memory version 0
- counts.new on lever-palantir: claimed 99, found 0. the summary says 99, but 0 ids in the answer are not seen in memory version 0

Nothing was written to this sandbox's memory or notes: `state/` holds only its copies of version 0. The run folder is `run/`; the copy of the code was removed after the run.
