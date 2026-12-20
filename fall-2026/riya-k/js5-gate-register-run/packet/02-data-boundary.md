# 02 Data boundary

Packet document 2 of 10. **The authoritative inventory is [REGISTER.md §1](../REGISTER.md)** (sources, public /
synthetic / personal labels, storage, retention, deletion). This page adds the exclusions and points to the files.

| Class | Files in this folder |
|---|---|
| public (board API bodies, as published) | `runs/20261213T215356Z-live/raw/*.json.gz`, re-check copies `runs/*/recheck-*-raw/` |
| public, derived | `runs/*/evaluated.jsonl.gz`, `proposal.json`, `summary.json`, `review-sheet.html`, `evalset/cases.json` (real cases) |
| synthetic | SEEDED eval cases in `evalset/cases.json` (`source: SEEDED`), the staged-failure folder (has `SEEDED.txt`), persona Arya |
| personal (mine) | `evalset/labels*.json`, `state/decisions/`, my name in `state/gate-log.jsonl` |

**Excluded (never in this folder):** my real résumé, contacts, tracker, Claude Code transcripts, credentials, caches
(`__pycache__/` is git-ignored). Third-party names inside public bodies are kept only as published, never extracted.

The boundary constrains the [action surface](03-action-surface-map.md): the agent can read only these files and the
two allow-listed hosts.
