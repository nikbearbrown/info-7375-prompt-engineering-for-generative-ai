# Premortem: the lost update, triggered on purpose

Prediction (PLAN.md v1, before the build): both workers read the notes at version N, each adds its note, both write; the second write silently erases the first worker's note.

| mode | both read | A did | B did | version after | notes before → after | A's note survived | B's note survived | lost update |
|---|---|---|---|---|---|---|---|---|
| naive | v2 / v2 | written (v3) | written (v3) | v3 | 16 → 17 | False | True | **True** |
| protocol | v2 / v2 | written (v3) | stale write refused, then re-read and re-applied (v4) | v4 | 16 → 18 | True | True | **False** |

Both trials ran on a copy of the real notes file after the day-2 run; the real file was not touched.
Raw results: `out/premortem/report.json`; each trial's notes file and its version history: `out/premortem/<mode>/`.
