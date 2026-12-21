# Stranger run

## A. Someone else ran it

My friend Deepthi D tested the project on December 20, 2026, using a Windows PC with PowerShell. Docker was not installed. They did not use Claude Code.

### What they did

They cloned the repository, then ran the unit tests, seal check, controlled-failure replay and scoring commands, in that order.

I gave them a short list of commands for this partial run. They did not work exclusively from the README.

They skipped Docker pull, the checker run, batch commands and baseline because Docker was unavailable.

### Where they got stuck, and what changed

| What happened | What changed | Commit |
|---|---|---|
| PowerShell rejected `&&` in the clone commands. | I put each command on its own line and added a Windows note covering python, UTF-8 and line endings. The replay output path moved to `out/`. | `4cfa8eaa` |
| Docker was unavailable. | The README now explains which commands work without Docker. | `70131b8d` |
| The seal check reported all 25 files as changed because Windows used backslashes in paths. | A test was written first, then the path handling was fixed. The tester confirmed the fix after `git pull`. | `dde02c10` |
| A test produced a ResourceWarning. | The test now closes the file. | `dde02c10` |

### What this run could not show

This partial run could not verify:
- The Docker sandbox or actual README execution on another machine.
- Claude's step listing and judgment.
- Another person reviewing and typing approval at the gate.

Evidence: [their terminal output](evidence/stranger-run/2026-12-20-windows-terminal.txt) (human observation; Windows username redacted, see [REDACTIONS.md](evidence/REDACTIONS.md)).
