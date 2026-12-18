# Gates

> Built from [`gate/gate-short-version.md`](../gate/gate-short-version.md) (authoritative; my decisions, 2026-12-18). Claude arranged the text into this structure; the decisions are mine (Omkar Salian).

## G1 — Send a reply (`send_reply`)
The only consequential action. Approver: **Omkar Salian**.

**What the approver sees** (CLI gate), for each pending draft: message ID, recipient list (to/cc), subject, full body, and the SHA-256 hash of exactly that payload.

| Decision | Effect |
|---|---|
| **Approve** | Saves an approval record: timestamp, approver name, and the exact SHA-256 hash shown. |
| **Refuse** | Marks the item refused, logs the reason, and blocks sending permanently for that item. |
| **Defer** | Leaves the item pending with an expiry timestamp (default 24 hours). After expiry the item needs a fresh decision. |

**Hash binding / stale approvals.** Before writing to `outbox/`, send recomputes the SHA-256 of the item. If even one character changed after approval, the send is refused and logged as a stale approval.

**While review is pending or deferred:** the item is never written to `outbox/`.

**Duplicates:** an item already in `sentIds` is never written again.

**Rollback limits:** "sending" only writes a local file in `outbox/`, which can be deleted by hand; the audit log is append-only and keeps the history. In a real deployment a sent email could not be recalled — that is why this gate exists.

## Calendar holds
`propose_calendar_hold` only adds a proposal to the queue; there is no tool that creates an event (decision 10), so no approval executes anything.

What the gate decisions produce is recorded in [evidence.md](evidence.md).
