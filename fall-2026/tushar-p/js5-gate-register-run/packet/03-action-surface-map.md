> Drafted by Claude Code on 2026-12-09; reviewed and accepted by Tushar Patel on 2026-12-10.

# 03 Action-surface map

Capability is what the code can do. Authority is who may make it happen.

| Surface | Capability (code) | Authority | External or irreversible? |
|---|---|---|---|
| **Read** | Saved raw files, `memory.json` and the persona listed in [config/gate.json](../config/gate.json); its own `out/` | None needed (read-only) | No |
| **Propose** | `propose` builds a packet in `out/packets/` with a fingerprint and machine decision ([agent/gate/__main__.py](../agent/gate/__main__.py)) | Me, by running the command | No |
| **Approve** | `review` records a yes only for the exact `APPROVE <fingerprint>` typed at a terminal ([APPROVAL.md §2](../APPROVAL.md#how-i-give-approval)) | Me only; a model, watcher or default cannot | No (local record) |
| **Write** | `execute` re-checks everything and claims the approval under a lock ([APPROVAL.md §2 item 9](../APPROVAL.md#2-when-the-agent-can-proceed)), then creates `out/approved/<name>.json` once with no overwrite ([BUILD-NOTES item 17](../BUILD-NOTES.md#choices-where-the-contracts-are-silent)) | A recorded, unexpired, unused yes for that fingerprint | Local. Create-once: a second write is refused, not undone |
| **Delete** | `delete-local` removes one file under `out/` and logs it | Me, with `--confirm` | Irreversible locally |
| **Send** | None. Sockets are blocked in-process for every `python -m agent.gate` command. The evaluation and recovery runners do not call that block; they read local files only. The post-review scripts in `evidence/post-review/` call `_block_network()` themselves ([BUILD-NOTES, dated record](../BUILD-NOTES.md#dated-implementation-record)) ([BUILD-NOTES item 18](../BUILD-NOTES.md#choices-where-the-contracts-are-silent)) | — | — |
| **Publish** | None in the agent | Me: `git commit` / `git push` are my actions, outside the agent | **Yes.** A push is external, and history keeps copies ([REGISTER.md](../REGISTER.md#data)) |

**The seam to watch.** The agent cannot publish, but I can publish its outputs by committing them. `evidence/live-run/` is not ignored, so committing it publishes my live decision record. I decided to commit it on 2026-12-09 ([REGISTER.md Changelog](../REGISTER.md#changelog); [02](02-data-boundary.md); [REGISTER-REVIEW G2](../REGISTER-REVIEW.md#g2-live-approval-records-now-have-a-copy-outside-the-ignored-folder)). That is a data-boundary decision, not an agent capability.

**Earlier surfaces this builds on.**

- JS1 chose "the least autonomy that suffices" ([ACTION-SURFACE.md](../../js1-contract-and-watch/ACTION-SURFACE.md#my-choice-the-least-autonomy-that-suffices)).
- JS2 put a protected write behind approval of exact bytes ([GATE.md, Permission policy](../../js2-loop-tools-diff/GATE.md#permission-policy)).
- JS5 makes no network requests. The gate CLI blocks sockets in-process; the evaluation, recovery and post-review runners read local files only and do not install that block (Send row above).
