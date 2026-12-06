# Claude CLI calls that failed (2026-12-06), kept as they happened

| Started (UTC) | Command | Result |
|---|---|---|
| 2026-12-06T21:00:44Z | `claude -p --model claude-opus-5-5 --tools "" ...` with review/review-prompt.md, inside the Claude desktop app's environment | `Invalid API key · Fix external API key` (the app's own key variables were inherited) |
| 2026-12-06T21:00:55Z | same, with the app's `ANTHROPIC_*` variables unset so the CLI uses my own login | `Failed to authenticate: OAuth session expired and could not be refreshed` |

No review text was produced by either call. The plan review was then done by a Claude Code subagent instead (review/review-v0.md says so).
