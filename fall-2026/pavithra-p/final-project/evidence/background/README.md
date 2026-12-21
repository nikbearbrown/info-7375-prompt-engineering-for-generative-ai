# Background evidence from the October pitch

Copied unchanged on 2026-12-17 from my pitch folder (`Prompt eng/final-project-pitch/evidence/`, also posted with the pitch). On GitHub the pitch copies are at [../../../final-project-film/evidence/](../../../final-project-film/evidence/) (path added 2026-12-20).

- `claude-reply-2026-10-11.png`: a real claude.ai reply, 2026-10-11. Asked for one command to delete .log files older than 7 days in `logs`, Claude gave `find logs -type f -name "*.log" -mtime +7 -delete` and advised previewing without `-delete`.
- `mtime-test.md`: the preview tested on my Mac (2026-10-11 by Claude Code, re-run by me 2026-10-13): the 7.5-day-old file was not matched.

These are why DryRun exists and why the controlled failure (GATE.md section 4, case X02) uses `-mtime +7`. On 2026-12-17 the same behaviour was seen in the BusyBox sandbox (GATE.md, the fact above section 1).
