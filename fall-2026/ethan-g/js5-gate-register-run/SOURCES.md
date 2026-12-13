# Sources

Ethan Gomes · INFO 7375 · 2026-12-12

## Data
- **The Greenhouse Job Board API**, public and read-only, for samsara, databricks, toast, klaviyo, datadog and the deliberate 404 board
  `samsara-does-not-exist`:
  - the list endpoint `https://boards-api.greenhouse.io/v1/boards/<board>/jobs?content=true`
  - the detail endpoint `…/jobs/<id>`, for the liveness lookups
- **The Lever Postings API**, public and read-only, for palantir, spotify, zoox and kraken:
  - the list endpoint `https://api.lever.co/v0/postings/<board>?mode=json`
  - the detail endpoint `…/postings/<board>/<id>`, for the liveness lookups
- **The snapshots** (each file with its sha256 in `manifest.json`):
  - `snapshot/2026-11-25/` (from JS3)
  - `snapshot/2026-12-06/` (from JS4)
  - `snapshot/2026-12-10/`, collected for this assignment
  - `snapshot/2026-12-12/`, collected for the second controlled failure (FAILURE.md §4)
- **The liveness lookups**: `out/*/lookups_*.jsonl`, and `out/2026-12-10/spotify_recheck.jsonl`. Each records the URL, the status, the
  time and the sha256 of the response body. The Spotify re-check was copied from the console output, not logged by the agent
  (AUDIT.md §3, D2e).
- **The Samsara 2026-10-31 baseline** (`baseline/`, from JS2). Not used in JS5.
- **The fictional persona Evan Gordon**: `persona/evan-gordon.resume.json`, from JS1. Its work authorization was added in JS5 (my
  decision, APPROVAL.md §8). No real résumé was used.
- **My JS3 hand labels**: `labels/labels.csv`, which helped choose the evaluation set.

## Code and specifications
- **My JS1–JS4 work.** JS5 started from my JS4 agent at commit `2153a51` (submitted in the course repository as `508c207b`):
  - the filter (FILTER.md, v1.3 then, v1.4 and v1.5 here)
  - the JS2 network policy and fetcher
  - the JS4 collector, memory store, plan checker and claim checks

  The packet links to JS1–JS4 in the course repository.
- **The Python standard library documentation**, for `hashlib`, `json`, `gzip`, `subprocess`, `os.isatty` (the interactive-terminal
  guard) and `unittest`.

## Web pages consulted by Claude (not by the agent)

On 2026-12-10, after Spotify's Lever board answered with an empty list, Claude ran a web search to see whether Spotify had moved its
job postings. The agent itself never fetched these pages: they are outside its allow-list (REGISTER.md §5).
- Spotify, "how we hire": https://lifeatspotify.com/how-we-hire (job links begin with `lifeatspotify.com/jobs` or `jobs.lever.co/spotify`)
- Spotify, "AI notice": https://lifeatspotify.com/ai-notice (names Lever as Spotify's applicant tracking system)
- Visualping, a Spotify job board change log: https://visualping.io/pages/spotify-job-board-alerts-4873069
- Hireflow, an applicant-tracking guide for Spotify: https://hireflow.net/ats-resume/spotify
- LoopCV, a Spotify company page: https://www.loopcv.pro/companies/spotify/ (it says Greenhouse, against Spotify's own pages)

## Course
- INFO 7375, Chapters 13–15, and the JS5 brief "The Gate, the Register, and the Supervised Run". The packet follows Chapter 15's ten
  documents.
- Not used: the Reallocation Engine, Lectern and Madison. No personal-brand material was written.

## Review and AI assistance
- **The audit:** a fresh Claude Code session, on 2026-12-10, after the final release. Its full reply is in AUDIT.md, Appendix A.
- **Claude Code (Claude Opus 5.5):**
  - wrote the code, the tests and the first drafts of every document, at my direction
  - ran the snapshot, the proposals, the gate, the seeded tests, the claim graph and the link checks
  - checked the reviewer's claims against the repo

  Which parts are mine and which are Claude's is set out in `SIGNOFF.md` and `FRICTIONAL.md`.
