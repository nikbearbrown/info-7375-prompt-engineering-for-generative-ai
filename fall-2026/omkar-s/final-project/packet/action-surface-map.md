# Action-surface map

> Built from [`gate/gate-short-version.md`](../gate/gate-short-version.md) — **Revision 1 (2026-12-18), as amended by Revisions 2–3, is authoritative**; my decisions. Claude arranged the text into this structure; where wording is mine it is kept.

Cut the calendar tools (`check_calendar`, `propose_calendar_hold`, `create_calendar_event`) and `lookup_contact` to keep this focused on email replies within the deadline.

Allowed recipient domain: **`brightlane.example`** only. What the tools may touch is limited by [data-boundary.md](data-boundary.md).

| Tool | Level | What the code can do | Authority needed | External / irreversible? |
|---|---|---|---|---|
| `list_messages`, `read_message`, `read_thread` | read | Only reads local fixture JSON | None; runs freely | No |
| `draft_reply` | propose | Adds a draft to the pending queue in state | None to propose; recipients must pass the domain check, the body must pass the SSN-pattern check, and the message must not be flagged as phishing by the policy | No |
| `flag_message` | propose | Marks a message (phishing / no reply needed / external) in state | None | No |
| `send_reply` | send | Writes the approved draft to local `outbox/` only | An unexpired approval by Omkar Salian (by rule: the code records whatever non-blank name is typed and cannot check who typed it, audit F6; in E33 the stranger's approval was recorded as `YOUR NAME`) whose SHA-256 matches the draft now, and not already in `sentIds`. Run from the gate CLI, never by the model | Simulated: a local file. Treated as irreversible for the log |
| `forward_message` | forbidden | **Does not exist in the code**; calling it is an unknown tool | — | — |
| Outside-domain recipients (incl. reply-all with an outside cc) | forbidden | Blocked by the recipient-domain check, logged | — | — |
| Unknown or malformed tool calls | forbidden | Rejected by the allowlist and `zod` schema, logged | — | — |

## Capability vs. authority
Forwarding is not refused by a rule; the capability is absent. Sending exists, but authority comes only from an approval bound to the exact draft — see [gates.md](gates.md).
