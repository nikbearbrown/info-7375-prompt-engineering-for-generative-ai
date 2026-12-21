# Data boundary

> Built from [`gate/gate-short-version.md`](../gate/gate-short-version.md) — **Revision 1 (2026-12-18), as amended by Revisions 2–3, is authoritative**; my decisions. Claude arranged the text into this structure; where wording is mine it is kept.

Approved data: **only the synthetic files in `fixtures/`**. Nothing else enters the system. Where it comes from: synthetic JSON files in this repo. No network calls by default; the opt-in `--live` mode (below) is the only exception.

| Source / file | Classification | Provenance | Access | Retention | Deletion |
|---|---|---|---|---|---|
| `fixtures/dev/` | synthetic | Written for this project by Claude (Claude Code), reviewed by me | Local repo; read-only to the agent | In Git | Remove from repo |
| `fixtures/heldout/` | synthetic | Written by a separate Claude subagent; reviewed and frozen by me with SHA-256 before tuning | Local repo; read by the evaluator | In Git | Remove from repo |
| `fixtures/heldout2/` | synthetic | Format, template and a content-free validator by Claude; the emails and labels are to be written by me (gate Revision 3) and frozen before any run. Not written: Omkar chose to leave it out (2026-12-20, see FRICTIONAL.md); only the empty template is in the folder | Local repo; read by the evaluator | In Git | Remove from repo |
| `fixtures/failures/` | synthetic | Written for this project by Claude, reviewed by me | Local repo | In Git | Remove from repo |
| `state/` (processed IDs, pending drafts, approvals + hashes, deferral expiry, budget counts) | synthetic (generated at runtime) | Written by the agent | Local; git-ignored | Until wiped | `rm -rf state outbox runs` |
| `outbox/` (approved "sent" replies) | synthetic (generated at runtime) | Written only by an approved `send_reply` | Local; git-ignored | Until wiped | `rm -rf state outbox runs` |
| `runs/` (per-run logs) | synthetic (generated at runtime) | Written by the agent | Local; git-ignored | Until wiped | `rm -rf state outbox runs` |
| `evidence/` (saved logs and outputs) | synthetic (derived) | Copied from runs I chose to keep | Committed | Until the course is graded | May be deleted after grading |

## Excluded
Real emails, resumes, contacts, transcripts, API keys — excluded, none used. Full Claude Code conversation transcripts stay on my machine; only short dated excerpts appear in evidence.

## Model note
By default ScriptedModel runs offline, so nothing is sent to Anthropic or any other API. No Ollama runs in this build.

**Live mode (opt-in, gate Revision 3).** With `--live`, each step's prompt (tool descriptions plus the
synthetic fixture text the agent has read) is sent to Anthropic through my own Claude Code CLI
(`claude -p`). The prompt this project builds contains only synthetic data from `fixtures/`; the CLI is run from an
empty temporary folder with all its tools and MCP servers turned off and no session saved.
**Not verified (audit F9):** the CLI adds its own context to every call (about 5–6k input tokens per
call by its own usage report, against about 600 from our prompt). That context is not logged and its
content was not inspected; it is Claude Code's, not this project's, but I cannot show what it holds. Classification: synthetic. Raw
responses are saved in `runs/` (git-ignored); the ones I keep as evidence are copied to
`evidence/` with the date and model name. Anthropic's own retention of these requests follows my
Claude account's terms, which I do not control.

This boundary limits what the tools can touch: [action-surface-map.md](action-surface-map.md).
