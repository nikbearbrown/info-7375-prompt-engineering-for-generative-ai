# Staged: the premortem, a crash between the notes and the memory

Made by `python3 tools/js4_demos.py premortem` on 2026-11-26T04:28:26Z, in this folder only: `state/` started as byte-for-byte copies of the live memory, and `runs/` holds the saved run `2026-11-20T114036Z` and the runs below. The live `state/` was not read for writing and is unchanged.

Aravind's prediction is in `js4/PREMORTEM.md`, committed in `dab3d60 2026-11-25T23:27:23-05:00`, before this run. This folder stages exactly that case.

1. Run 1 of W1 replays the saved OpenAI answer against a copy of the memory (version 0, last read on 2026-11-09), with `--pause-before-write 20`. It passes the checker, creates notes version 1, builds memory version 1, and is stopped with SIGKILL during the pause before creating it: no cleanup code runs.
2. Run 2 of W1 replays the same answer, to the end.

| | After run 1 was stopped | After run 2 |
|---|---|---|
| Notes versions | notes.v0.json, notes.v1.json | notes.v0.json, notes.v1.json |
| Notes in the newest version ("new kept") | 102 (3) | 102 (3) |
| OpenAI memory versions | none (still version 0) | ashby-openai.v1.json |
| The run's report | none | written: finished |
| The run's last trace line | approval | exit |
| Temporary files left in `state/` | .ashby-openai.v1.json.tmp-9665-94585ff8 | .ashby-openai.v1.json.tmp-9665-94585ff8 |

Each part of the prediction against what happened:

- Held: The notes hold a "new kept" entry while the OpenAI memory is still the older version.
- Held: The stopped run has no completion report.
- Held: Run 2's note keys keep the facts from being written again.
- Held: The notes and the memory are out of sync only until the next run completes.

Run 1's folder: `runs/demos/js4-premortem/runs/2026-11-26T042801.373555Z-W1`. Run 2's folder: `runs/demos/js4-premortem/runs/2026-11-26T042823.814434Z-W1`.

## Also seen, beyond the prediction

- **A temporary file is left behind.** Run 1 was stopped after writing its memory version under a temporary name and
  before creating the version from it, so the cleanup never ran: `state/.ashby-openai.v1.json.tmp-9665-94585ff8`
  stayed, and run 2 did not remove it. Nothing reads it (a version is only a file named `<board>.v<N>.json`), so the
  memory is right, but no step reports or clears such a file.
- **"Temporarily" depends on the posting.** Run 2 brought the memory back in line because the same posting was still
  listed. Had it disappeared before the next run, the memory would never record it and its "new kept" note would stay
  without a matching memory fact. The note still names its source (memory version 0 and the answer's SHA-256), so it
  is labeled, not false, but the two would stay out of sync.
