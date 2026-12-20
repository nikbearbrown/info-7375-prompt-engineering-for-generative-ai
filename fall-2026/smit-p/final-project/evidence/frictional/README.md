# Frictional audits

Run with nikbearbrown/frictional at `ad1df6f` (cloned 2026-12-13), from `~/Developer/frictional`:

```bash
./frictional audit ~/Developer/waypoint --out <new folder> --run
```

- `2026-12-13-before/`: first audit, no `--run`, at commit `4778643`. P1: FRICTIONAL.md had 0 entries in the course template.
- `2026-12-13-after/`: after the fixes in `28fa5e2` (working directory just before that commit), with `--run`: setup, 75 tests
  and serve passed in a clean `python:3.12-slim` container. Remaining next steps are P2 only: LICENSE, and the fields
  that are Smit's to write (Attempts, Learning and uncertainty, CONTRIBUTIONS personal/explain, PREDICTIONS).
- `2026-12-15-after-review-fixes/`: after the fixes for the 10 review findings (uncommitted working directory on
  2026-12-15), with `--run`: setup, 88 tests and serve passed in a clean container; no next steps. The audit still reads
  PREDICTIONS.md as having no filled prediction (the two template entries are blank).
