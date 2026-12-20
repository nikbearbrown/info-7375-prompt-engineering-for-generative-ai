# DRIVER'S SEAT: who did what

*Claude wrote the left column from this session's actual history (2026-12-13/14). **Atharva writes the right column and the last section.***

## What Claude (Opus 5.5, Claude Code desktop) did

- Read the October pitch and the hand-run planted-fault evidence. Found the October sandbox venv and the source parquet, and checked its SHA-256 against the recorded one.
- Proposed and wrote:
  - the data slicing (`data/make_data.py`)
  - the 16-fault catalogue
  - the contract
  - the premortem
  - the budget
  - all tests
  - the 11 failure cases with predictions
- Wrote all code in `sf/`.
- Ran:
  - every test
  - the heuristic loop (v0 and v1)
  - the failure cases
  - the held-out evaluation (the controlled-failure trigger)
  - the dbt cross-check with a fixture approval
- Found and fixed its own bugs (FRICTIONAL.md): `unique_rows` SQL, the truncated heuristic, a loop attribute error.
- Drafted every document in this folder, marking what Atharva must confirm.
- Started a separate Claude subagent as reviewer.
- **On 2026-12-15 and 2026-12-17:**
  - ran the README from a fresh clone and fixed the two problems it found (`4632098`);
  - posted the branch to GitHub with a COMMIT_MAP;
  - fact-checked each of Atharva's texts against the commits before inserting it;
  - rewrote DEMO.md;
  - **built the MCP server at Atharva's request** (contract and tests first, `6bd8c0b`; code `1b2177d`), after advising that it wait until after the deadline.
- **Started the final on the JS5 job-search agent before Atharva corrected it to Seeded Faults.** That work is set aside on branch `final-project-js5-attempt`.

## What Atharva did

- Chose **Seeded Faults** as the project domain in October (running Great Expectations and dbt hands-on on the first planted-fault test, and checking Claude's summary of the dbt-expectations README) and redirected Claude away from the JS5 job-search agent onto a fresh `final-project` branch on 2026-12-13.
- Verified the unit test suite (`44/44` initially) and ran round-2 repro scripts (`r2_baseline_report.py`, `r5_empty_suite.py`, `tests.test_review2_fixes`) locally before entering all 19 audit rulings in `AUDIT_NOTE.md`.
- Committed round-2 audit predictions (`865d432`) before the independent reviewer ran, hitting the `--baseline` validation gap (`P4`, Round 2 Finding 1).
- Authored the 8-test manual baseline (`suites/atharva.json`) before viewing per-fault held-out results (`H01–H08`), investigated the 1,212 dev false alarms on `fare_and_total_consistency` (finding VendorID 1 surcharge double-counting), widened its tolerance to `<= 4.5` (`2aeb77b`, SHA-256 `6d2af6c56f12`), and ran the 10-seed baseline comparison (`c041d3c`: `4/8` held-out faults caught with `0` false alarms, including `H08`).
- Inspected all 7 proposed tests in `out/run-20261214-heuristic-v2` (`91c1a3372056`) and rejected the proposal at the human gate (`7e1fba3`) because `tpep_pickup_datetime_range` was pinned to Jan 1–10 dev dates and held-out evaluation showed 3 noisy tests with `1/8` catches; confirmed `sf.export` refused with `E1`.
- Selected recovery option (c)—combining `keep_redundant` (`abec652`) with 13 revisions in `revision.json`—inspected and approved all 29 tests in `out/run-20261214-recovery-keep-r1` (`c9f2b0532e8a`, committed `3d5dc91`), exported the dbt project, and executed the one-time `--reserve` evaluation (`9059e83`: `5/8` caught, `3/29` noisy).
- Wrote the recovery narrative (`4f32c4d`), human observation log in `packet/07-evidence.md` §D (`83243c9`), the `narrow` transfer decision (`packet/10-transfer-reflection.md`), and dated first-person entries in `FRICTIONAL.md`.
- **Stranger run:** done Dec 19 by Ethan G. (Claude Code–assisted).
- **Demo recording:** recorded Dec 18 (4:43).

## What stays mine, and why

- **Rejecting a suite that passed every dev check (`91c1a3372056`, `7e1fba3`):** On `dev` data, the v2 heuristic suite had `0` false alarms and `7/8` fault catches, so the loop treated it as a clean plateau. Reviewing the SQL at the gate showed `tpep_pickup_datetime_range` hardcoded to `2024-01-01 00:04:58` through `2024-01-10 23:47:37`—a rule guaranteed to page on every future production partition. Only a human reviewer looking at operational context can reject a rule that optimizes training-slice metrics while breaking on real calendar time.
- **Choosing tolerance `<= 4.5` on `fare_and_total_consistency` (`2aeb77b`):** A strict accounting equality (`<= 1.0`) failed on `1,212/5,000` clean dev rows because VendorID 1 records double-count surcharges inside `extra`. Dropping the test would have eliminated noise at the cost of blindness to fare tampering; widening to `<= 4.5` kept clean false alarms at `0` while still catching `H08` on held-out data. Balancing alert fatigue against defect coverage is a domain judgment call that cannot be delegated to min/max profiling.
- **Owning the misses when human domain limits are incomplete (`trip_distance <= 57.2`, `9059e83`):** During recovery, I replaced sample bounds on `PULocationID`, `fare_amount`, `passenger_count`, and categorical codes, but left `trip_distance_range` at its dev-observed maximum of `57.2`. On the reserve slice, that unrevised bound fired on the 5,000-mile `H03` fault yet also failed on `2` clean trips over `57.2` miles, disqualifying the test as noisy (`lost only to noise: H03`). Because the human approver decides which bounds ship to dbt, missed threshold reviews stay directly on me.

