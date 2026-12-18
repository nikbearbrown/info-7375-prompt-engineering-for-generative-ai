# Data boundary

> Built from [`gate/gate-short-version.md`](../gate/gate-short-version.md) (authoritative; my decisions, 2026-12-18). Claude arranged the text into this structure; the decisions are mine (Omkar Salian).

Approved data: **only the synthetic files in `fixtures/`**. Nothing else enters the system.

| Source / file | Classification | Provenance | Access | Retention | Deletion |
|---|---|---|---|---|---|
| `fixtures/dev/` (mailbox, contacts, calendar, expected outcomes) | synthetic | Written for this project by Claude (Claude Code) and reviewed by me | Local repo; read-only to the agent | In Git for reproducibility | Remove from repo |
| `fixtures/heldout/` | synthetic | Written by a separate Claude subagent; frozen by SHA-256 before tuning | Local repo; read only by the evaluator | In Git | Remove from repo |
| `fixtures/failures/` (deliberate failure cases) | synthetic | Written for this project by Claude, reviewed by me | Local repo | In Git | Remove from repo |
| `state/` (processed IDs, pending queue, approvals with hashes, budget) | synthetic (derived from fixtures) | Generated at run time | Local only; git-ignored | Until `npm run clean` | `npm run clean` |
| `outbox/` ("sent" replies) | synthetic (derived) | Written only by an approved send | Local only; git-ignored | Until `npm run clean` | `npm run clean` |
| `runs/` (per-run logs) | synthetic (derived) | Generated at run time | Local only; git-ignored | Until `npm run clean` | `npm run clean` |
| `evidence/` (saved logs and outputs) | synthetic (derived) | Copied from runs I chose to keep | Committed to Git | Until the course is graded | May be deleted after grading |

## Exclusions
Real emails, résumés, contacts, conversation transcripts, API keys — **excluded** (none used, none committed). Full Claude Code transcripts stay on my machine; only short dated excerpts appear in evidence.

## Model data
`ScriptedModel` runs offline, so no data is sent to Anthropic, OpenAI, or any external service. No Ollama or live-model runs are included in this build. Runs make no network calls.

## Privacy
No real person's data is used; every person is fictional, so there is no one to consent or contest a result.

This boundary constrains what the agent may touch: see [action-surface-map.md](action-surface-map.md).
