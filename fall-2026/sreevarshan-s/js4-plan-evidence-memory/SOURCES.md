# SOURCES.md — Job-Search Agent 4

Where the data in this repo comes from, and how AI assistance was used.

## Data

| Source | Path | Used for |
|---|---|---|
| JS3 filter results (47 passed of 1779) | `eng_job_3/output/filter_results.json` | Which postings to check; filter reason and description flag for scoring |
| JS3 scorer (weights 60/20/20, set by me in JS3) | `eng_job_3/js3/scorer.py` | worker_a's scores. Loaded read-only; its sha256 is recorded in every worker_a note |
| JS3 shortlist packet | `eng_job_3/output/shortlist_packet.json` | Confirming the gone posting in the run report was on the JS3 shortlist |
| JS2 raw Greenhouse file, Databricks | `eng_job 2/output/raw/20261106T191045895303Z-greenhouse-databricks.json` | Posting URLs (absolute_url), joined by id |
| JS2 raw Greenhouse file, Stripe | `eng_job 2/output/raw/20261106T191046089299Z-greenhouse-stripe.json` | Posting URLs (absolute_url), joined by id |
| JS2 raw Lever file, Spotify | `eng_job 2/output/raw/20261106T191046946413Z-lever-spotify.json` | Posting URLs (hostedUrl), joined by id |
| JS2 fetcher | `eng_job 2/js2/fetch.py` lines 22–23 | Confirming the API hosts and board names |
| Greenhouse job board API | `https://boards-api.greenhouse.io/v1/boards/{databricks,stripe}/jobs/{id}` | Step 2 liveness, 2026-11-30 |
| Lever postings API | `https://api.lever.co/v0/postings/spotify/{id}` | Step 2 liveness, 2026-11-30 |
| Board job lists (one-off, approved) | the same hosts' list endpoints | Confirming the 12 gone results (PLAN.md 6c) |
| Bundled inputs (added 2026-12-01) | `inputs/` (built by `js4/bundle_inputs.py`; originals' sizes and sha256 in `inputs/MANIFEST.json`) | What the code reads since 2026-12-01: the 47 passed filter rows, the matching 47 JS2 raw records (unchanged), shortlist ids and titles, and an unchanged copy of the JS3 scorer. Lets the project run from a clean extraction |
| AI-assisted external cross-check by ChatGPT, 2026-11-30 | `output/external_checks/JS4_AI_Assisted_External_Check.md` | A second look at six postings against public career pages. Kept exactly as received |

The JS2 and JS3 files are read-only inputs and were not modified. A test checks the JS3 and JS2 files' hashes before and after loading. Since 2026-12-01 the code reads the bundled subsets in `inputs/` instead of the sibling folders; `python3 -m js4.bundle_inputs --check` re-derives them from the originals and compares byte for byte.

## AI assistance

All code, tests and generated output files were written by Claude (Claude Code), following my instructions:

- PLAN.md v0.1: drafted by me with assistance from Claude in a separate conversation (not this Claude Code session), then supplied as text and committed unchanged (cc04f2d). This drafting credit was added on 2026-12-01; earlier versions of this file did not mention it. Later versions (v0.2–v0.4) were edited by Claude at my direction. Claude's review findings are in Section 6. My own verification of those findings is in Section 6a, separate from Claude's checks in 6b.
- `js4/load_postings.py`, `js4/liveness.py`, `js4/memory.py`, `js4/workers.py`, `js4/verify.py`, `js4/run_report.py`, `js4/run_2.py`, `js4/stale_write_demo.py`, `js4/trigger_premortem.py`, `js4/bundle_inputs.py`, `js4/fresh_not_true.py`, and all of `tests/`: written by Claude to my specification. Claude made the choices it reported to me, including:
  - a 200 response is "live" only if the body's id matches
  - a request is started only if it can finish within the time budget
  - postings are matched on board and id
  - the diff has an extra other_changes group
  - Step 5 adds check d (the trace)
  - notes are appended under a lock
- `output/liveness_results.json`: from the live run on 2026-11-30. `output/confirmation/`: Claude's one-off check, run with my approval.
- `output/PREMORTEM.md`: text supplied by me, written as given. Claude changed run_workers to append under a lock first, so the "What the design does" section matches the code.
- `output/TOOL_EVIDENCE_MATRIX.md`: structure and claims supplied by me. Claude re-ran each check and filled in the Result column.
- `README.md`, `SOURCES.md`, `FRICTIONAL.md`, `SIGN_OFF.md`: drafted by Claude for my review. I signed SIGN_OFF.md on 2026-11-30 after reviewing it.

### Other AI tools

- **ChatGPT** made the external cross-check in `output/external_checks/JS4_AI_Assisted_External_Check.md` on 2026-11-30. It chose six postings, one live and one gone from each company, and looked them up with a web retrieval service. I did not perform these six web checks myself; I reviewed the report and its conclusion. The file is copied unchanged (sha256 f4fa8bef…c5b0af).
- Claude Code then compared the report's six ids with `output/liveness_results.json`. All six ids and statuses match, and all six agree with the board-list check in `output/confirmation/`. The only difference is a trailing space in one saved title (databricks 8656900002).
- This check is separate from the Terminal checks I ran myself, which are listed in SIGN_OFF.md's "How" line.

### What I decided

- The six steps, their order, the budgets, and the stop conditions in PLAN.md.
- Running the liveness check against the real APIs, and the one-off board-list confirmation.
- Recording my verification of the six review findings (PLAN.md 6a).
- Run 2 reuses run_1's data instead of waiting for a real second day.
