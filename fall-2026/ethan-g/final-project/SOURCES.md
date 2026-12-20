# SOURCES: what was used, who wrote what, and the licences

Ethan Gomes · INFO 7375 final project · 2026-12-18

## Data (public)

| Source | What was used | Where it is recorded |
|---|---|---|
| [NYC TLC Trip Record Data](https://www.nyc.gov/site/tlc/about/tlc-trip-record-data.page), published by the NYC Taxi & Limousine Commission | Monthly Parquet files from `https://d37ci6vzurychx.cloudfront.net/trip-data/`: yellow September 2026 (development), yellow October 2026, February 2025 and June 2026, green September 2026 and October 2026. Five columns of each: pick-up and drop-off times, passenger count, trip distance and fare. | Each file's sha256 is in `results/2026-12-17-dev/data.json`, `results/2026-12-17-green-dev/data.json`, `heldout/MANIFEST.json` and `heldout/MANIFEST-v2.json`. The files themselves are not committed; `setup_data.py` downloads and checks them. |
| TLC documentation, from nyc.gov: [yellow data dictionary](https://www.nyc.gov/assets/tlc/downloads/pdf/data_dictionary_trip_records_yellow.pdf), [green data dictionary](https://www.nyc.gov/assets/tlc/downloads/pdf/data_dictionary_trip_records_green.pdf), [trip record user guide](https://www.nyc.gov/assets/tlc/downloads/pdf/trip_record_user_guide.pdf) | Downloaded by hand in a browser on 2026-12-17 and split into passages for the agents' `search_docs` tool | `docs_index/MANIFEST.json` (URLs and sha256). The passages are committed in `docs_index/`; the PDFs are not. |
| pandera 0.29.0's own docstrings | One passage per built-in check and schema parameter, in the same search corpus | `build_docs.py`, `docs_index/` |

**Terms:** the TLC trip records and documentation are public data published on nyc.gov and used under the
[NYC.gov Terms of Use](https://www.nyc.gov/html/data/terms.html). The
[AWS open-data registry entry](https://registry.opendata.aws/nyc-tlc-trip-records-pds/) for the same records lists
that page as their licence. The City provides public data without warranty of completeness or accuracy. Nothing here
was obtained by scraping, and no browser user agent was spoofed: when a download was blocked, Ethan downloaded the file
by hand.

## Software

| Package | Version | Licence | Used for |
|---|---|---|---|
| pandas | 2.3.3 | BSD-3-Clause | tables |
| numpy | 2.4.6 | BSD-3-Clause (with 0BSD, MIT, Zlib and CC0-1.0 parts) | seeded sampling and planting |
| pyarrow | 26.0.0 | Apache-2.0 | reading and writing Parquet |
| pandera | 0.29.0 | MIT | the checks the writer writes, and their validation |
| mcp | 2.3.0 | MIT | the agents' tool servers (`datasentry/server.py`) |
| rank_bm25 | 0.2.2 | Apache-2.0 | `search_docs` ranking |
| snowballstemmer | 3.0.1 | BSD-3-Clause | search version 2's word stemming |
| pypdf | 7.4.1 | BSD-3-Clause | reading the documentation PDFs (`build_docs.py`) |
| duckdb, dbt-core, dbt-duckdb | 1.5.6, 1.10.23, 1.10.1 | MIT, Apache-2.0, Apache-2.0 | the October comparison only (`dbt_compare/`) |
| great_expectations | 1.25.0 | Apache-2.0 | the October comparison only (`gx_check.py`) |
| Python | 3.11.14 | PSF License | everything |

The licences are as declared in each installed package's metadata.

**Claude** (Anthropic), used under Anthropic's terms:
- **Inside the system:** Claude Code runs each agent (2.1.351 from the controlled-failure rerun onwards; 2.1.346 for the wiring check and the first two controlled-failure runs) as a headless session. The planner is claude-sonnet-5-5, and the writer is claude-opus-5-5 at high effort.
- **Building the system:** Claude Code with Claude Opus 5.5 (claude-opus-5-5) as Ethan's coding assistant. In October, the Claude desktop app with Opus 5.5 wrote the checks in `claude-checks/`.

## What Ethan wrote

- **The contract:** [CONTRACT.md](CONTRACT.md), versions 1 and 2, written by Ethan. He made every edit himself, choosing which of Claude's suggested wording changes and fixes to use. Before version 2 was committed, Claude applied, at his request, seven typing fixes (spacing, capitals, punctuation) and added "In version 1," to two lines.
- **His decisions:** [packet/version-2-decisions.md](packet/version-2-decisions.md) (the cleaning rules, the unseen month, the headroom and date rule, the stop-point pause, the declared runs), and every gate decision and reason in `approved/gate-log.jsonl`.
- **His predictions and notes:**
  - [packet/06-premortem.md](packet/06-premortem.md), written before building;
  - [packet/predictions.md](packet/predictions.md), [packet/predictions-green.md](packet/predictions-green.md) and [packet/predictions-v2.md](packet/predictions-v2.md);
  - [packet/controlled-failure-stop-point.md](packet/controlled-failure-stop-point.md).
- **The search evaluation's questions:** `eval/retrieval_questions.json`.
- **His packet documents:** brief, plan, gates, audit note, transfer reflection, the sign-off, the driver's seat and FRICTIONAL.
- **The October pitch** (the brief, the film and its build files), which is kept outside this folder.

Ethan also ran every live run except the wiring check, which Claude ran at his request, and every gate and every scoring after approval.

## What Claude contributed

- **The code, written from the contract, tests first:**
  - everything in `datasentry/`;
  - the top-level scripts (`setup_data.py`, `build_v2.py`, `cleaning_evidence.py`, `get_green.py`, `freeze_heldout.py`, `build_docs.py`, `run_tests.sh`, `run_demo.sh`, and the October first-run scripts);
  - every test in `tests/`.
- **The prompts inside the system:** the planner's and writer's prompts in `datasentry/run.py` and `datasentry/extras.py`, written from the contract.
- **The records' layout and the run report:** [results/run-report.md](results/run-report.md), generated from the records by `datasentry/report.py`.
- **Documents:**
  - this file, [README.md](README.md), [REQUIREMENTS-MAP.md](REQUIREMENTS-MAP.md) and [STRANGER-RUN.md](STRANGER-RUN.md) (to be written from Ethan's account of the run; pending);
  - drafts of the data boundary, action-surface map, evidence and artifact for Ethan to check;
  - examples and fact checks for Ethan's decisions and predictions, which Ethan then wrote himself.
- **Model output inside the records:** the planners' plans and the writers' checks in `runs/` are model output from claude-sonnet-5-5 and claude-opus-5-5, recorded verbatim. They are the subject of the evaluation, not code anyone wrote.

**How to tell in git:** in this repository every commit shows Ethan as its author. Commits that end with a `Co-Authored-By: Claude` line are Claude's; the others are Ethan's own.
