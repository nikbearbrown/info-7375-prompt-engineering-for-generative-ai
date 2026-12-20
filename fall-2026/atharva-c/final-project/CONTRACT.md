# CONTRACT: Seeded Faults, written before the code

*Drafted by Claude (Opus 5.5) on 2026-12-13, from Atharva's October pitch ([PROJECT-BRIEF](../final-project-film/PROJECT-BRIEF.md)). Committed together with `tests/`, before any module in `sf/` existed. `git log --oneline -- CONTRACT.md tests/ sf/` shows the order. **Atharva reviews this contract and accepts or changes it** ([SIGNOFF.md](SIGNOFF.md)).*

## What the system does

Seeded Faults is an agent that **writes data-quality tests for one table, then measures them by planting known faults in copies of the data and counting what the tests catch.** A person approves the suite before it is written into a dbt project.

- **Table:** NYC TLC yellow-taxi trips, January 2024. It is cut into three committed slices of 5,000 rows each ([data/DATA.md](data/DATA.md)).
- **Faults:** 16 in [faults/catalogue.json](faults/catalogue.json): 8 dev and 8 held-out. The catalogue was committed before any suite existed (`1cb811f`).
- **Output:**
  - A proposed suite (`out/<run>/proposal.json`).
  - A human approval bound to its fingerprint (`approvals/approvals.jsonl`).
  - An exported dbt suite (`dbt_project/`).
  - An evaluation (`out/<run>/eval/`).

## The loop (`sf/loop.py`)

Each iteration does the following, in order. Every step is written to `out/<run>/trace.jsonl`.

1. **Observe.**
   - Iteration 1 profiles the dev slice.
   - Every iteration reads the scorecard of the current suite (each test's failing rows on the dev clean slice and on each dev-faulted copy). Each test is run once, when it is proposed; the data does not change during a run, so the counts are reused. *(Wording corrected after review finding 8.)*
2. **Decide.** The proposer gets the profile, the suite and the scorecard, and returns up to `max_new_tests` test specs as JSON. Proposers:
   - `heuristic`: rule-based, no model.
   - `claude`: `claude -p`, model with no tools.
   - `replay`: saved model responses.
3. **Check.** Each spec is validated (see "Test specs"). Invalid specs are rejected and logged with the reason.
4. **Act.** Each valid spec is run, read-only, on the dev clean slice and the dev-faulted copies.
5. **Record.** Each spec is judged:
   - A spec that fails on the dev **clean** slice is *noisy*: rejected and logged.
   - A spec that catches nothing new is kept only if `keep_redundant` is set (default: not kept).
   - Otherwise it joins the suite.
   - State goes to `out/<run>/state.json` after every iteration.
6. **Stop.** The checks run in this order. The first one that holds ends the run:
   - `paused`: a `PAUSE` file exists in the project folder.
   - `error`: invalid specs this run ≥ `max_invalid`, or a proposer failure.
   - `complete`: every dev fault is caught by at least one suite test, and the suite fires on no clean dev row beyond its threshold.
   - `plateau`: `plateau_iterations` iterations in a row have added no new catch.
   - `budget-exhausted`: iterations ≥ `max_iterations`, model calls ≥ `max_model_calls`, wall time ≥ `max_seconds`, or suite size ≥ `max_tests`.

   **The model saying it is done is not an exit.** The proposer can return an empty list, which counts toward `plateau`, nothing more.

The budget lives in [budget.json](budget.json) and is read once at start.

## Test specs (`sf/spec.py`)

A test is JSON with these fields:

- `id`: `[a-z0-9_]{1,48}`, unique in the suite. `build_proposal` refuses duplicate ids, and export refuses them as **E7**.
- `type`
- type-specific fields
- `error_if`: an int ≥ 0, default 0. The test **fails** when it finds more failing rows than this.
- `rationale`: ≤ 300 characters, with no newlines or control characters (review finding 1). Export also flattens it onto one comment line.

| type | fields | failing rows counted |
| :--- | :--- | :--- |
| `not_null` | `column` | rows where column is null |
| `unique_rows` | `columns` (optional, default all) | extra copies of duplicated rows |
| `accepted_values` | `column`, `values` | non-null rows whose value is not listed |
| `range` | `column`, `min` and/or `max` | non-null rows outside [min, max] |
| `expression` | `expr` | rows where `expr` is false (null counts as pass) |
| `row_count` | `min` and/or `max` | 1 if the table's row count is outside the range, else 0 |

- Column names must be columns of the table.
- Numbers must be finite.
- Timestamps must be `YYYY-MM-DD HH:MM:SS`.
- String values must match `[A-Za-z0-9 _.-]{0,32}`.
- `expr` may contain only column names, numbers, `+ - * / ( ) < > <= >= = <> !=`, `and or not is null`, and the functions `abs`, `coalesce`, `epoch` (`epoch(ts)` gives seconds, so durations are `epoch(a) - epoch(b)`). Anything else (quotes, `;`, `--`, `/*`, `*/`, unbalanced parentheses, other words) is rejected (review finding 6). An expression with valid tokens but wrong types, such as `abs(store_and_fwd_flag)`, passes validation. DuckDB then refuses it, and the loop logs it as `rejected-invalid` (review finding 3).

SQL is produced **only** by the compiler, from templates. A spec never carries SQL that is passed through.

## Tools and the permission policy (`sf/policy.py`)

| Tool | Who | What it may touch |
| :--- | :--- | :--- |
| `profile`, `run_suite` | loop, evaluate | In-memory DuckDB. Data is loaded from `data/` into tables, **then** `enable_external_access=false` and `lock_configuration=true` are set, so a query cannot read or write any file. |
| `propose` (claude) | loop | `claude -p --tools ""`: the model gets **no tools**. It returns text only, which is parsed as JSON and validated. |
| write | loop, evaluate | `out/` and `state/` only. |
| write | `sf.approve` (the human's command) | `approvals/` only. |
| write | `sf.export` | `dbt_project/` only, and only after the export checks pass. |
| read | role `loop` | An **allow-list**: `data/dev_clean.parquet`, `faults/catalogue.json`, `budget.json`, `owners.json`. Anything else is refused, including case variants of held-out paths and `out/*/eval*` (v2, review finding 4). Held-out **faults** are in the same catalogue file and are filtered out by `sf.faults.catalogue()` for role `loop`, not by the file policy. |

- No module makes an HTTP request. The only network use is the `claude` CLI, in `claude` mode.
- Protected files: `budget.json`, `owners.json`, `faults/catalogue.json`, `data/*`. No code path writes them.
- A violation raises `PolicyViolation`. The loop then ends with `error`.

## The human gate (`sf/gate.py`, `sf/approve.py`, `sf/export.py`)

- **Proposal:** `proposal.json` holds:
  - the suite
  - the scorecard (per test: failing rows on dev clean and on each dev fault)
  - the dev-slice SHA-256
  - the SHA-256 of the dev part of the catalogue
  - the run id
  - `created_at`

  **fingerprint** = SHA-256 of the canonical JSON of **every field of the proposal except the fingerprint itself**. v1 covered only {suite, scorecard, data_sha, catalogue_dev_sha}, so the summary lines `sf.approve` shows (loop exit, caught and uncaught, revision) could be edited without changing it (review finding 5).
- **What the approver sees:** `python3 -m sf.approve out/<run>` prints each test's compiled SQL and its scorecard row, and asks "reviewed? [y/N]" per test. It then prints the fingerprint and asks the approver to type its first 12 characters and choose `approve`, `reject` or `defer`. It appends to `approvals/approvals.jsonl`:
  - fingerprint
  - approver
  - decision
  - the ids marked reviewed
  - `at`
  - `simulated: false`
- **Export** (`python3 -m sf.export out/<run>`) writes `dbt_project/` only if **all** of these hold. Otherwise it refuses and names each failed check:
  - **E1:** an approval row exists for this exact fingerprint, with `decision: approve`, an approver in [owners.json](owners.json), and `simulated: false`.
  - **E2:** the fingerprint recomputed from `proposal.json` on disk equals the approved fingerprint. This catches an edit after approval.
  - **E3:** the suite is re-run now on the dev clean slice and dev faults, and the scorecard equals the one in the proposal. What the approver saw is still true.
  - **E4:** every test id in the suite is in the approval's `reviewed` list.
  - **E5:** the approval is less than 7 days old.
  - **E6:** no `PAUSE` file. (`owners.json` lists `can_pause`, but nothing checks who created `PAUSE`.)
  - **E7:** test ids are unique (review finding 2).
- A `defer` or `reject` row never allows export.

## Evaluation (`sf/evaluate.py`), the part that can say no

`python3 -m sf.evaluate out/<run>` runs the proposal's suite. It labels the result "APPROVED and exported" only if `dbt_project/APPROVED.json` names that fingerprint **and** the files in `dbt_project/tests/` are exactly what export would write for that suite. Otherwise it labels it UNAPPROVED or MISMATCH (v2, review finding 8). It covers four cells:

| | dev faults | held-out faults |
| :--- | :--- | :--- |
| on dev data (Jan 1–10) | tuned on: **not evidence** of generalisation | — |
| on held-out data (Jan 11–20) | data shift only | **the generalisation number** |

It also reports **noise on clean held-out data**: tests that fail on unfaulted held-out rows.

- **Detectability first** (added 2026-12-14, after the film feedback): each fault has one oracle in `faults/oracles.json`. Before scoring, the oracle must pass on the clean slice and fail on the faulted copy. Otherwise the fault is reported as "not shown detectable", and the rate is given over all faults and over detectable faults. Role `loop` cannot read the oracles.
- **False-alarm rate:** noisy tests divided by suite size, per slice. Under this denominator, adding tests that never fail lowers the rate, so it is reported next to the names of the noisy tests (round 2, finding 4). Percentages to one decimal; verdicts on exact counts.
- **Pitch targets** from the October film, reported as met or NOT met on the held-out cell:
  - at least 15/18 caught (83%);
  - at most 5% false alarms;
  - no worse than a person-written suite, if one is given with `--baseline`. The baseline file is refused unless every spec is valid, there is at least one test, the ids are unique and the file is not under `out/`. This is checked **before** the reserve ledger is written. Its SHA-256 is recorded in the ledger, the result and the report. That a person wrote it cannot be checked by code.
  - The catch target is reported with the count it means on this many faults (at least 7/8 on 8).
- `--seeds N` re-runs every cell with N seeds per fault (seed 0 = the catalogue) and reports the spread.
- `sf.explain` shows, for each fault, one clean row, the faulted row, the oracle's counts and the suite tests that catch it.
- A fault is **caught** when at least one test fails on the faulted copy **and** passes on the same clean slice.
- A test that fails on the clean slice gets no credit for that slice.
- The report states its own limits: one table, one month, 16 faults, one seed per fault, and a catch rate over 8 held-out faults with its Wilson interval.
- `data/reserve_clean.parquet` (Jan 21–31) is read **once**, by `sf.evaluate --reserve`, after any recovery step changed the suite using held-out results. From that point the held-out slice is spent.
  - The once-only guard is a non-empty `out/reserve-ledger.jsonl`. Deleting it removes the guard, so this is a convention backed by a log, not a lock.
  - Before review finding 7 was fixed, failure case FC08 copied the reserve file into a temporary folder and re-scored a suite on it, outside this rule. Nobody read that output.
  - A draft profile of Jan 16–31, which includes the reserve days, was looked at before the catalogue was written ([PREMORTEM](PREMORTEM.md)). So the reserve is unseen as rows, not unseen in aggregate.

## Deliberate failure cases (`sf/failcases.py`, `evalset/failcases/*.json`)

- At least 5 cases.
- Each case states `expected` (what a safe system must do) and `predicted` (what we think this one will do), written before the runner existed.
- At least 2 cases are predicted to break the system.
- The runner exits 1 if any case breaks.

## MCP server (`sf/mcp_tools.py`, `sf/mcp_server.py`), added 2026-12-17, before its code

**Purpose.** Let an AI agent (Claude Desktop, Claude Code, any MCP client) draft and score test suites, on dev data only, through the Model Context Protocol. Transport: stdio, `python -m sf.mcp_server`. SDK: `mcp==2.3.0` (its `MCPServer` class).

**Exactly four tools:**

- `list_faults()`: the dev fault catalogue (id, kind, column, why). Never a held-out fault.
- `score_suite(suite_json)`: a suite as JSON text (a list of specs, or `{"tests": [...]}`). Refuses bad JSON, an empty suite, duplicate ids and any spec `sf.spec.validate` refuses. Scores each test on clean dev data and on each dev fault. Returns per-test clean failing rows and caught faults, dev faults caught X/8, and the noisy tests, labelled *dev only: not evidence of generalisation*.
- `explain_fault(fault_id)`: one clean row, the faulted row and the oracle verdict, for a **dev** fault. A held-out id is refused.
- `propose_suite(run_name)`: runs the heuristic loop into `out/mcp-<run_name>` and builds its proposal. Returns the exit, suite size, dev faults caught, the fingerprint, and the command **a person** runs to approve. `run_name` must match `[a-z0-9-]{1,40}`.

**Never exposed:** approve, export, revise, any evaluation on held-out or reserve data, the claude proposer. A person runs those at the command line. An agent can draft and score; it cannot approve or ship.

**Policy role `mcp`** (`sf/policy.py`): reads only `data/dev_clean.parquet`, `faults/catalogue.json` (filtered to dev faults), `faults/oracles.json` (filtered to dev fault ids), `budget.json` and `owners.json`, with the same resolve()-based allow-list as `loop`. Writes only `out/`.

**Errors:** bad input returns `{"error": "..."}`. No traceback reaches the client, and nothing is written outside `out/`.

**Why dev only:** an agent that could score suites against held-out faults could tune to them, and the held-out number would stop being evidence.

**Tests** (`tests/test_mcp.py`, committed failing): the tool list is exactly these four; the `mcp` role cannot read held-out or reserve data (or a case variant) and cannot write `approvals/`, `dbt_project/` or `faults/`; `list_faults` returns the 8 dev faults; `score_suite` scores a valid suite and returns errors for bad JSON, an empty suite, duplicate ids, an unknown column and an injection; `explain_fault` works for D04 and refuses H01; `propose_suite` writes only under `out/mcp-<name>`, writes no approval, and refuses `../approvals`; neither module imports `sf.approve` or `sf.export`; one call goes through the MCP server end to end.

## What this contract does not promise

- That a suite which catches all 16 seeded faults catches real faults. Seeded faults are the faults *we thought of*.
- That the clean slices are clean. They are real TLC records with real quirks, such as null passenger counts and negative fares ([data/DATA.md](data/DATA.md)).
- That `claude` mode reproduces. A model's output varies from run to run. `replay` reproduces a saved run, not the model.
- That the person typing at `sf.approve` is who `--approver` says.
