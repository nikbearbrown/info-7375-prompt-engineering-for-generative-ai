# The independent checker's two helpers: what they were told and what they opened

The outside review's finding 9: the claim that the checker's author never read the gate had no record. These files are
that record, taken on 2026-12-09 from the subagent transcripts Claude Code keeps on this laptop.

| Helper | When (UTC) | Brief, word for word | Every file it opened and command it ran |
|---|---|---|---|
| 1. wrote `tools/check_approval.py` and its tests from APPROVAL.md 1.1 (draft) | 2026-12-07, 04:39 to 05:10 | [1-writer-BRIEF.md](1-writer-BRIEF.md) | [1-writer-FILES.md](1-writer-FILES.md) |
| 2. brought it to the approved APPROVAL.md 1.1 | 2026-12-07, 22:47 to 23:03 | [2-update-to-1.1-BRIEF.md](2-update-to-1.1-BRIEF.md) | [2-update-to-1.1-FILES.md](2-update-to-1.1-FILES.md) |

**What the record shows:** both briefs forbid opening the gate's code (`job_agent/approval.py`, `approval_cli.py`) and
its tests. Neither helper opened any file in `job_agent/` or either gate test file. Helper 1 read APPROVAL.md and
GATE.md, and also looked at FILTER.md, `boards.json`, saved board answers and other tools for the repo's conventions.
Helper 2 read only APPROVAL.md and the checker's own two files.

**What it cannot show:** the gate's code was in the same folder, and `git diff --stat` (helper 1) lists changed file
names with line counts. A transcript records the calls a helper made; it is Claude Code's own record, kept on this
laptop, not an outside one. Paths are masked: `<repo>` is this repo, `<scratchpad>` and `<tasks>` are Claude Code's
temporary folders.
