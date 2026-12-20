# Claude CLI calls that failed (2026-12-06), kept as they happened

| Started (UTC) | Command | Result |
|---|---|---|
| 2026-12-06T21:00:44Z | `claude -p --model claude-opus-5-5 --tools "" ...` with review/review-prompt.md, inside the Claude desktop app's environment | `Invalid API key · Fix external API key` (the app's own key variables were inherited) |
| 2026-12-06T21:00:55Z | same, with the app's `ANTHROPIC_*` variables unset so the CLI uses my own login | `Failed to authenticate: OAuth session expired and could not be refreshed` |

No review text was produced by either call. The plan review was then done by a Claude Code subagent instead (review/review-v0.md says so).

## Later the same day

| Started (UTC) | What | Result |
|---|---|---|
| 2026-12-06T21:24:27Z | probe `claude -p 'Reply with exactly: PROBE-OK'` with the flags in PLAN.md v1 §6, before re-login | `OAuth session expired` |
| ~21:25 | I ran `claude auth status` in my own Terminal | `loggedIn: true`, but `authMethod: api_key` from `ANTHROPIC_API_KEY` in my `~/.zshrc`, a 26-character value that is not a real key (`Invalid API key` when used, 21:26:50Z) |
| ~21:27 | I ran `unset ANTHROPIC_API_KEY` then `claude auth login` in my Terminal (NEU account, browser) | — |
| 2026-12-06T21:28:05Z | same probe, `ANTHROPIC_*` unset, outside the command sandbox (the login lives in the macOS keychain) | `authMethod: claude.ai`; reply `PROBE-OK`, model `claude-opus-5-5` |

**What this showed:** `claude --version` succeeded through all of it, and `claude auth status` said `loggedIn: true` while the only credential was a key that could not work. Neither one shows that a call will succeed. Only a real call does. This is the review's CE1 (PLAN.md §10).
