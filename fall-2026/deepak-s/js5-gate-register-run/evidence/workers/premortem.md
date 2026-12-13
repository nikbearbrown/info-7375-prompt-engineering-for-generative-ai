# Premortem: written before the failure was triggered

Recorded 2026-12-06 14:03 EST through AskUserQuestion. Committed before any worker ran against the real notes
file: notes/notes.json was at version 0 and run 20261206T190004Z had no workers.json yet.

**Predicted failure** (Deepak, chosen from options drafted by Claude Code): "Both workers read notes version k, both write k+1, and one worker's update is lost."

**What I expect the design to do** (Deepak, chosen from options drafted by Claude Code): "I expect one worker's write to be rejected as stale, that worker to re-read and write again, and the notes to end at version 2 with both workers' entries."

**How it will be triggered.** The command is `python -m jobwatch workers --run runs/20261206T190004Z --race`.
Worker A covers the Greenhouse boards and worker B covers the Lever and Ashby boards. They run as
two threads. `--race` makes both read the same notes version and wait at a barrier before either
writes, which is exactly the predicted interleaving. A SEEDED control then runs the same
interleaving without the compare-and-swap, to show the failure is real when the design's check is
absent.
