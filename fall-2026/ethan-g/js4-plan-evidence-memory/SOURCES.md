# Sources

## Data
- **Greenhouse Job Board API**, public and read-only, for samsara, databricks, toast, klaviyo, datadog and the deliberate 404 board
  `samsara-does-not-exist`:
  - the list endpoint `https://boards-api.greenhouse.io/v1/boards/<board>/jobs?content=true`
  - the detail endpoint `…/jobs/<id>`, for the liveness lookups
- **Lever Postings API**, public and read-only, for palantir, spotify, zoox and kraken:
  - the list endpoint `https://api.lever.co/v0/postings/<board>?mode=json`
  - the detail endpoint `…/postings/<board>/<id>`, for the liveness lookups
- **Day 1:** my JS3 snapshot, collected 2026-11-25 (`snapshot/2026-11-25/manifest.json`, with a sha256 for each file).
- **Day 2:** collected 2026-12-06 by Run A (`snapshot/2026-12-06/manifest.json`).
- **The liveness lookups:** made 2026-12-06 by Run B (`out/2026-12-06/liveness_*.jsonl`, each with the URL, status, time and the body's
  sha256).
- **The Samsara 2026-10-31 baseline** (`baseline/2026-10-31/`, from JS2). Used only to check the reviewer's criticism #11 (46% of
  postings gone in 25 days). It is not loaded into memory.
- **The fictional persona Evan Gordon** (`persona/evan-gordon.resume.json`), from my JS1. No real résumé was used.
- **My JS3 hand labels** (`labels/labels.csv`, 72 postings). Used to choose the dropped-off lookups and as the C7 check.

## Code and specifications
- **My JS1–JS3 work.** The JS3 code at commit `be80e94` (submitted in the course repo as `5adebcf8`): FILTER.md v1.3 and
  `jsagent/filter.py`, the snapshot loader, the JS2 network policy and fetcher. JS2's `GATE.md` (the retry rule, the budgets, the
  permission policy).
- **Python standard library documentation**, for `os.open` with `O_EXCL` (the lock), `os.replace` (the atomic rename), `gzip`,
  `hashlib`, `subprocess` and `unittest`.

## Course
- INFO 7375, Chapters 10–12, and the JS4 brief "The Plan, the Evidence, and the Memory".

## Review and AI assistance
- **The plan review:** a fresh Claude Code session, 2026-12-06. It reviewed PLAN.md v0.1 (commit `723bbce`) against the brief and also
  read the repo. Its 19 criticisms are in PLAN.md §11.
- **Claude Code (Claude Opus 5.5):**
  - wrote the code, the tests and the first drafts of the documents, at my direction
  - ran the dry runs, the real runs and the SEEDED runs
  - checked the reviewer's factual claims against the repo

  Which parts are mine and which are Claude's is set out in `SIGNOFF.md` and `FRICTIONAL.md`.
