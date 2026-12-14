# SOURCES

## What I used

| Source | Use | License / terms |
| :--- | :--- | :--- |
| NYC TLC Trip Record Data, `yellow_tripdata_2024-01.parquet` | the table under test (3 slices committed) | public data published by NYC TLC; terms on the TLC trip-record page |
| DuckDB 1.5.6 | sandboxed query engine | MIT |
| dbt-core 1.12.5, dbt-duckdb 1.11.0 (optional) | runs the exported suite | Apache-2.0 |
| Python 3.12 standard library | everything else | PSF |
| Claude Code CLI 2.1.283 (optional) | the `claude` proposer | Anthropic terms, Atharva's account |
| My October pitch and planted-fault evidence | starting point and first fault | mine |

## Who wrote what

| Part | Claude (Opus 5.5, Claude Code desktop, 2026-12-13/14) | Atharva |
| :--- | :--- | :--- |
| Project idea, target role, alternatives check, first planted fault | — | October 2026 ([pitch](../final-project-film/PROJECT-BRIEF.md)) |
| `sf/` code, `tests/`, `data/make_data.py`, `faults/catalogue.json`, `evalset/failcases/` | wrote all of it | *TODO-ATHARVA: what you reviewed or changed* |
| CONTRACT, PREMORTEM, packet, CONTROLLED_FAILURE, SIGNOFF and DRIVERS_SEAT structure, DEMO script, this file | drafted, with `TODO-ATHARVA` marking what is yours to confirm or write | *TODO-ATHARVA* |
| `faults/oracles.json` (one detectability oracle per fault), `sf/explain.py`, `--seeds`, `--baseline` | wrote all of it, after the film feedback; tests first (`29efd5a`) | *TODO-ATHARVA: check each oracle against its fault* |
| Person-written baseline suite (`suites/atharva.json`) | did not choose any test, column, bound or rationale. Translated six of Atharva's expressions into the equivalent `accepted_values`/`range` form (the expression allow-list has no `in` or quotes), suggested the dev-only diagnostic queries, offered tolerance options for the fare-sum test and applied the one Atharva chose (B, `<= 4.5`). Suggested an option A that broke the 300-character limit; it was rejected by the validator and withdrawn. | the 8 tests, bounds and rationales; the fare-sum investigation on dev and the choice of B. *TODO-ATHARVA: confirm or correct* |
| Audit predictions | Claude's set in `review/PREDICTIONS.md` | *TODO-ATHARVA: yours* |
| Review findings | a separate Claude subagent with fresh context (`review/findings.md`) | rulings: *TODO-ATHARVA* |
| Approval, recovery, decision, stranger run, recording | — | *TODO-ATHARVA* |

No Claude reply produced by the system (the `claude` proposer) is shown anywhere. None existed as of 2026-12-14.
