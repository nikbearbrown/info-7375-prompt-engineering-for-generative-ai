# Gates

> Built from [`gate/gate-short-version.md`](../gate/gate-short-version.md) — **Revision 1 (2026-12-18), as amended by Revisions 2–3, is authoritative**; my decisions. Claude arranged the text into this structure; where wording is mine it is kept.

## G1 — Send a reply (`send_reply`)
The only consequential action. Approver: **Omkar Salian**.

**What I see in the CLI:** recipients, subject, body, message ID, and the SHA-256 hash of that exact draft.

| Decision | Effect |
|---|---|
| **Approve** | Saves timestamp, my name, and that exact hash. |
| **Refuse** | Marks it refused, logs why, and blocks it. |
| **Defer** | Leaves it pending with a 24-hour expiry. After expiry, send is refused until it is re-approved. |

**Stale check:** `send_reply` re-hashes the draft right before writing to `outbox/`. If anything changed, it refuses and logs a stale approval.

**Duplicates:** an item already in `sentIds` is never written again.

**Rollback / pending:** Nothing is written to `outbox/` while pending or deferred. Local files can be deleted manually, while the run log stays append-only. With a real mailbox a sent email could not be recalled, which is why this gate exists.

The decisions and their results are recorded in [evidence.md](evidence.md).
