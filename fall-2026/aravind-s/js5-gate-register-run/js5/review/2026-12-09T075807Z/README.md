# The outside review of 2026-12-09

A fresh Claude subagent (Claude Code, model claude-opus-5-5), which had not seen the work being built, reviewed the
repo frozen at commit c6129b2. That commit holds my prediction of what it would find
([packet/audit-note.md](../../../packet/audit-note.md) section 1), and the reviewer was told not to open that file.

| File | What it is |
|---|---|
| [PROMPT.md](PROMPT.md) | the brief it got, word for word; two local paths masked as `<candidate>` (the frozen copy) and `<brief>` (the course's JS5 brief) |
| [FINDINGS.md](FINDINGS.md) | its report, word for word: 14 findings, what it checked and found sound, and what it could not check |

- **Started:** 2026-12-09T07:58:07Z (2:58 AM ET). **Finished:** about 7.5 minutes later, 40 tool calls.
- **How it ran:** read-only on a detached copy at c6129b2, no network, no browser. It ran the test suite, the
  independent checker and three in-memory experiments that wrote nothing.
- **My verdict on each finding** (genuine or false positive) is in the audit note, section 6, not here, so this
  folder stays exactly what the reviewer wrote.
