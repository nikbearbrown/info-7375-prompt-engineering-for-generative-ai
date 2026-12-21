# 02 · Data boundary
*The file list is facts (Claude Code). **The label, the reason and the retention are mine** (Anisha). Labels: public, synthetic, internal, personal, unknown.*

| Source or file | What it holds (fact) | My label | My reason | My retention and deletion |
|---|---|---|---|---|
| 5 public job boards (Greenhouse: klaviyo, datadog, stripe, lyft; Lever: palantir) via their public APIs | job postings, fetched by GET | | | |
| `data/<run>/raw/` (not committed, `.gitignore`) | the boards' raw API responses | | | |
| `data/<run>/corpus_*.jsonl.gz`, `summary_*.json` | the postings as collected: id, title, location, full text | | | |
| `state/seen.json`, `state/versions/` | memory: every posting id seen, status, dates | | | |
| `state/notes.json` | worker notes | | | |
| `state/approvals.jsonl` | my approvals: name, time, fingerprint | | | |
| `persona/resume.json` | the fictional persona Nadia Okafor | | | |
| `eval/dev/`, `eval/heldout/` | my blind labels | | | |
| `out/` | proposals, live checks, gate decisions, evaluation, failure run | | | |
| `review/` | the reviewer's prompt and raw reply | | | |
| My real résumé, contacts, job tracker, chat transcripts | not in this folder | | | |
