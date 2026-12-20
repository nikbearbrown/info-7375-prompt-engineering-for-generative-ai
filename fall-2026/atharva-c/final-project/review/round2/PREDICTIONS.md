# Audit round 2: predictions (written before the review)

**Scope of round 2:** only the code added after round 1, for the film feedback, at commit `7e84694`:

- `faults/oracles.json` and `oracles()` / `reseeded()` in `sf/faults.py`
- `sf/evaluate.py`: `detectable()`, the false-alarm rate, the pitch targets, `--seeds`, `--baseline`
- `sf/explain.py`
- `tests/test_film_feedback.py`

**Rule:** these predictions are committed before the reviewer is launched. The reviewer gets a fresh context, the code and the contract, and neither these predictions nor round 1.

## Atharva's predictions

Date: 2026-12-13

- **P1 (Oracle isolation leak in `faults/oracles.json`):** Even if the loop cannot read `faults/oracles.json` directly, `sf.explain` or the evaluator imports both the fault definitions and the oracle queries in the same process—meaning an unguarded import or shared state could let a proposer module inspect oracle checks at runtime, or let an oracle check pass vacuously on an empty/filtered table.
- **P2 (Unescaped sample row values in `sf.explain` Markdown output):** `sf.explain` prints raw clean and mutated row values into `explain.md`; string values containing pipes (`|`), newlines, or Markdown/HTML syntax from the parquet file could break table formatting or inject unintended markup into the generated report.
- **P3 (Multi-seed state bleed across `--seeds 10` iterations):** When `sf.evaluate --seeds 10` runs multiple seeds per fault in a single DuckDB session, temporary mutated tables or views from seed *N* might persist or collide with seed *N+1* if table cleanup relies on `CREATE TABLE IF NOT EXISTS` rather than explicit `DROP TABLE` / replacement.
- **P4 (Schema/path validation gaps in `--baseline suites/atharva.json`):** Because `--baseline` accepts an external user-authored JSON file, missing required keys, unallow-listed SQL expressions, or duplicate test IDs inside the baseline suite might bypass the contract checks that enforce rules on generated suites—causing either an unhandled crash during evaluation or misleading fault-by-fault comparisons.
