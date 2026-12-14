# Data

| File | Label | What it is | Rows | SHA-256 | Who may read it |
| :--- | :--- | :--- | ---: | :--- | :--- |
| `dev_clean.parquet` | **public** | NYC TLC yellow-taxi trips, pickups 2024-01-01 to 01-10, reservoir sample (seed 7) | 5,000 | `6809c24842fbd7cd7c14e1c2d8c4a44b93c3310c5ba1b57c4006fa64c44534c5` | loop, evaluate, export, revise |
| `heldout_clean.parquet` | **public** | same source, pickups 01-11 to 01-20 (seed 11) | 5,000 | `772bcea943573a9cff83a947d13da53d27f67be20cda47befb8ebb2090514425` | evaluate only |
| `reserve_clean.parquet` | **public** | same source, pickups 01-21 to 01-31 (seed 13) | 5,000 | `5e515e12c40c9226f365844e8490d61153d60dbf46778beb8fa77d4bb883000b` | `evaluate --reserve`, **once** |
| `make_data.py` | written by Claude | rebuilds the three slices from the source file; byte-identical across runs (checked 2026-12-13) | — | — | — |

**Source.** [NYC Taxi & Limousine Commission trip record data](https://www.nyc.gov/site/tlc/about/tlc-trip-record-data.page), file `yellow_tripdata_2024-01.parquet`. Atharva downloaded it on 2026-10-09 for the pitch (`../final-project-film/evidence/2026-10-09-first-planted-fault/`), SHA-256 `c4d59da7bbc8abaeeeb1727947ee93d9891a71acb42854bd80db1571b2030510`. The file is public. It is not committed (50 MB). The three 5,000-row slices are committed, so a fresh clone needs no download.

**Persons.** Trip records name no passenger or driver. The fields are times, TLC zone ids (not addresses), amounts and vendor codes. No personal data was added. No other dataset was joined in.

**"Clean" means "not faulted by us".** These are real records with real quirks. In `dev_clean`: 234 null `passenger_count`, 69 negative `fare_amount` (refunds or adjustments), 1 dropoff before pickup. In `heldout_clean`: 242, 57 and 0. The reserve slice was not profiled; nobody looks at it before the single reserve evaluation.

**Retention and deletion.** The slices stay in the repository as long as the project does. The source parquet stays in Atharva's `~/Projects/seeded-faults-sandbox/` and can be deleted at any time; only `make_data.py` needs it. Run outputs in `out/` are derived from public data and are committed as evidence. Nothing is sent anywhere, except in `claude` mode: then the dev profile (column statistics of public data) and the suite go to Anthropic through the `claude` CLI. Those prompts are saved in `out/<run>/model/`.
