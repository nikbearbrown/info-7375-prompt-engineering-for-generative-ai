# claude CLI authentication checks, 2026-12-06

Each check was one tool-less call: `claude -p "Reply with the single word: ok" --tools "" --strict-mcp-config --no-session-persistence --output-format json`, run from an empty temp folder.

| UTC | is_error | result (first 150 chars) |
|---|---|---|
| about 22:07 (before premortem trigger #3) | true | Failed to authenticate: this login reached its time limit and cannot be renewed. Run `claude auth login` to sign in again, or use `claude setup-token` |
| 22:09:47 (before the planned day-3 live run) | true | the same message |

The day-3 live run was **not started**. Its 6 extract prompts would go to the same failing CLI. Sending them would have repeated the day-2 failure (`evidence/runs/20261206T214729Z-day2-live/claude-calls.json`) with nothing changed, which is an identical retry.

**Later, 2026-12-06 (appended after an external audit):** Aravind logged in interactively. The day-3 live run then ran at 22:16:52Z (`20261206T221652Z-day3-live`, commit `895b11ec`); all 6 claude calls returned `ok`.
