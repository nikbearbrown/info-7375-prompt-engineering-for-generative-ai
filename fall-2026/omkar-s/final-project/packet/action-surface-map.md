# Action-surface map

> Built from [`gate/gate-short-version.md`](../gate/gate-short-version.md) (authoritative; my decisions, 2026-12-18). Claude arranged the text into this structure; the decisions are mine (Omkar Salian).

Allowed recipient domain: **`brightlane.example`** only (`.example` is reserved and can never be a real company). Data the tools may touch is limited by [data-boundary.md](data-boundary.md).

| Tool | Capability (what the code can do) | Level | Authority needed | External / irreversible? |
|---|---|---|---|---|
| `list_messages`, `read_message`, `read_thread`, `lookup_contact`, `check_calendar` | Read the synthetic fixtures | read | None; runs freely | No |
| `draft_reply` | Add a draft to the pending queue in `state/` | propose | None to propose; recipients must pass the domain validator and the draft must pass the ID-pattern check | No |
| `propose_calendar_hold` | Add a hold proposal to the pending queue | propose | None; a hold is never executed | No |
| `flag_message` | Mark a message (phishing / suspicious / no reply needed) | propose | None | No |
| `send_reply` | Write the approved payload to `outbox/` | send | An unexpired approval by the approver whose SHA-256 matches the payload now; not already sent. Called only from the gate CLI, never by the model | Simulated: writes a local file only. Treated as irreversible for the audit log |
| `create_calendar_event` | — | — | **Dropped** (decision 10): holds stay proposals | — |
| `forward_message` | **Does not exist in the code** (decision 11) | — | — | — |
| Any unknown or malformed call | Rejected by the tool allowlist and `zod` schema, logged | forbidden | — | — |
| Any recipient outside `brightlane.example` | Rejected by the recipient-domain validator, logged | forbidden | — | — |

## Capability vs. authority
- Forwarding is not refused by a rule; the capability is absent.
- Sending exists as a capability, but the authority comes only from an approval bound to the exact payload. See [gates.md](gates.md).
