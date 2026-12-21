# 02 · Data boundary

Labels by the course policy: public, synthetic, internal, personal, unknown.

| Source / file | Label | Stored | Kept | Deleted by |
|---|---|---|---|---|
| `data/Chinook_Sqlite.sqlite` (Chinook sample database, MIT-style license in `data/CHINOOK-LICENSE.md`) | **public** (its customers and employees are invented sample people, not real persons) | this folder, in git; sha256 frozen in `eval/FROZEN.md` | for the course | `git rm` |
| `eval/dev.json`, `eval/heldout.json` (questions + gold SQL) | **synthetic** (written for this project with Claude, checked by me) | git; held-out frozen by sha256 | for the course | `git rm` |
| `runs/*/log.jsonl`, `card.json` (agent prompts, model replies, SQL, results) | **synthetic** (model output about public data); contains no personal data | git | for the course | `git rm` |
| `evidence/probe-*.json` (Claude CLI session ids, cost) | **internal** (my account's session metadata, no credentials) | git | for the course | `git rm` |
| `eval/spot-check.json` (my hand check) and decision records | **personal** (my name and my judgments), shared on purpose as evidence | git | for the course | `git rm` |
| The stranger's second check (if done) | **personal**: their first name only, with their consent ([STRANGER-RUN.md](../STRANGER-RUN.md)) | git | for the course | `git rm` on request |
| My Claude Code conversation transcripts | **personal** | my machine only, **not** in the repo | n/a | n/a |
| The demo video (mp4) | **personal** (my voice and screen) | Canvas zip only; **not** in GitHub (`.gitignore` *.mp4); filename + sha256 in README | for the course | Canvas |

**Never in the repo:** credentials or API keys (the agent uses my Claude Code login through the `claude` CLI; no key is
read or stored), my résumé, contacts, transcripts, caches (`.gitignore`).

**Git history caveat:** `git rm` removes a file from the current tree, not from history. Nothing personal beyond my
name, my judgments and a stranger's first name is committed, so this is accepted.

Back: [01-brief.md](01-brief.md) · Next: [03-action-surface-map.md](03-action-surface-map.md)
