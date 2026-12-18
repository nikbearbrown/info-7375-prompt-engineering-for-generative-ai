# Capture run simulated-capture

Written by `python3 -B -m fineprint collect` (`fineprint/collect.py`); nothing here is typed by hand.

- Exit: **finished**: every board was usable.
- Approval: `simulated-capture:2` (run ID and request limit).
- Started 2000-01-01T00:00:00Z, ended 2000-01-01T00:00:01Z: 2 requests sent in 1.5 s.
- Budgets: 10 s per request, 1 s between requests, 180 s per run, at most 2 requests (the approval's limit).

| Board | Endpoint | HTTP | Outcome | Postings | Saved body (gzip) | SHA-256 of the body | Reason |
|---|---|---|---|---|---|---|---|
| greenhouse/simulated | `https://boards-api.greenhouse.io/v1/boards/simulated/jobs?content=true` | 200 | usable | 2 | `raw/greenhouse-simulated.body.gz` | `9c959b1dd0450a11ffb8a8dba113bc42df56a5bf2035b047e14304909e861099` |  |
| ashby/simulated | `https://api.ashbyhq.com/posting-api/job-board/simulated` | 200 | usable | 1 | `raw/ashby-simulated.body.gz` | `1aa40c3f17b0c4d5df6cee13f24c9dc57caecbf5c13053ced92242af14244286` |  |

Each body was saved and hashed before it was read. `trace.json` holds every request with its time; `jobwatch.corpus.load` checks each saved body against it before reading the postings.
