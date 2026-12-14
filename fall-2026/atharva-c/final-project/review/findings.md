# Independent review findings

- **Reviewer:** a Claude subagent (Opus 5.5) with fresh context, started from this session on 2026-12-14.
- **Brief:** read CONTRACT.md, then `sf/` and `tests/`, and find contract breaks, evaluation flaws, fault-injection bugs and unsupported claims. It was told not to read the reserve slice or run `--reserve`, and not to write to the real project.
- **What it reviewed:** commit `8957e8a`, before the packet documents were committed (`0d34237`).
- **Repro scripts:** copied to `review/repro/`. They were run in scratch copies.
- **Text:** the report below is as the reviewer returned it. Only the formatting is lightly condensed.

*Rulings, genuine or false positive, are Atharva's. See [AUDIT_NOTE.md](../AUDIT_NOTE.md).*

---

The reviewer changed nothing in the real project folder. It never read `data/reserve_clean.parquet` or ran `--reserve`. Every approval row below is a fixture written inside a scratch copy. Unit tests at review time: 25/25 OK.

### 1. A test's `rationale` is written raw into the exported dbt SQL, so an approved test can be made to always pass in dbt. HIGH (reproduced)

- **Where:** `sf/export.py:36` puts `t.get('rationale')` after a `--` comment. `sf/spec.py` only checks that the rationale is a string of at most 300 characters, so newlines are allowed.
- **Reproduction** (`e4.py`): a scripted proposer returns the rationale `"fare_amount is never null in dev\nselect 0 as failing where false\nexcept all\n--"`. Then the script runs loop, propose, a fixture approval and `sf.export`.
- **What happened:**
  - Export printed `EXPORTED`, because E1–E6 all passed. E3 re-scores the sandbox SQL, not the dbt file.
  - The dbt file became `select 0 as failing where false except all select failing from (...) where failing > 0`.
  - On dev with 50 nulled fares, it returns no rows. That is a dbt PASS.
- **Why it matters:** this breaks "SQL is produced only by the compiler" and E3's promise. A proposer (the model) controls this field. `sf.evaluate` scores the sandbox SQL, not the exported file.
- **Visibility:** `sf.approve` shows the text after `why:`, not as SQL. That terminal control characters could hide it is inferred, not reproduced.
- **Fix suggested:** reject `\n`, `\r` and control characters in `rationale`, or escape them in `dbt_sql`.

### 2. `sf.revise` can produce duplicate test ids, and export then silently drops an approved test. MEDIUM (reproduced)

- **Where:** `sf/revise.py` lets `--set <id>.id=...` through and never checks uniqueness. The scorecard dict and the export filenames are keyed by id.
- **Reproduction:** `python -m sf.revise out/run-20261213-heuristic --by x --why test --set 'fare_amount_not_null.id="no_duplicate_rows"'`
  - Output: dev caught 6/8 (it was 7/8). The suite has 7 tests but 6 distinct ids.
  - After propose, a fixture approval and export, the output was `EXPORTED 7 tests`, but there are only 6 files. The not_null test is gone.
- **Why it matters:** this is the recovery tool, used right before the reserve run. The approver approves 7 tests and dbt gets 6, and `sf.evaluate` would score 7 and report "APPROVED and exported".
- **Fix suggested:** reject duplicate ids in revise, and assert unique ids in `build_proposal` and `export_checks`.

### 3. A spec that passes validation but is wrongly typed crashes the loop: no exit status, no report. MEDIUM (reproduced)

- **Where:** `sf/spec.py` checks tokens but not types. `sf/loop.py` calls `score_test` with only `Stop` and `PolicyViolation` handled.
- **Reproduction** (`e2.py`): `{"id":"bad","type":"expression","expr":"abs(store_and_fwd_flag) > 0"}` passes validation. The same happens with `epoch(fare_amount) > 0` and `store_and_fwd_flag + 1 > 0`.
  - Running it raises `BinderException ... abs(VARCHAR)`.
  - `out/crash/` then holds only `profile.json` and `trace.jsonl`. There is no `report.json` or `state.json`, and no `exit` event.
- **Why it matters:** this breaks "invalid specs are rejected and logged" and "every run ends in one of five exits". One plausible model output kills a claude run after model calls were spent.
- **Fix suggested:** catch `duckdb.Error` around `score_test` and treat it as rejected-invalid.

### 4. The held-out guard is an exact, case-sensitive path deny-list; role `loop` can load held-out data and read held-out faults. MEDIUM (reproduced; no current path where an attacker picks the file name)

- **Where:** `sf/policy.py` compares the resolved path to the two held-out filenames with `==`. Held-out faults are filtered in `sf/faults.py`, not in the policy.
- **Reproduction** (`e1.py`):
  - `Policy('.', 'loop').check_read('data/HELDOUT_CLEAN.parquet')` is allowed. On case-insensitive macOS, `Sandbox` loaded 5000 rows, the first pickup being 2024-01-11.
  - `check_read('faults/catalogue.json')` returns all 8 held-out faults to role `loop`.
  - `out/run-20261213-heuristic/eval/result.json` is readable by role `loop`.
- **Why it matters:** the separation holds only because the loop hard-codes `DEV` and the claude proposer gets no tools. `test_loop_cannot_read_heldout` checks only the exact lowercase paths.
- **Fix suggested:** `os.path.samefile` or a case-folded comparison, an allow-list for role `loop`, and denying `out/*/eval*` to role `loop`.

### 5. What the approver sees is not all bound by the fingerprint. MEDIUM-LOW (reproduced)

- **Where:** the fingerprint covers only {suite, scorecard, data_sha, catalogue_dev_sha}. `sf.approve` also shows `loop_exit`, `dev_caught` and `dev_uncaught`, and the proposal carries `revision`. `approve.py` claims the yes is "bound to exactly what was on screen".
- **Reproduction:** a revised proposal that really catches 6/8 was edited to say `loop_exit:"complete"`, `dev_uncaught:[]` and `revision.by:"someone-else"`.
  - `sf.approve` accepted it and printed `loop exit 'complete'` and `NOT caught: none`.
  - Export passed E2 and printed `EXPORTED`.
- **Fix suggested:** fingerprint everything that is displayed, or recompute the summaries from the scorecard.

### 6. An expression can escape its SQL template, and `/* */` comments are accepted. LOW (reproduced)

- **Where:** `sf/spec.py` does not check that parentheses balance, and pastes `expr` into `not coalesce((<expr>), true)`.
- **Reproduction:**
  - `"fare_amount > 0), 1=1) or coalesce((1=1"` validates and compiles to a query that returns 5000.
  - `"fare_amount > 0 /* tpep_pickup_datetime */"` is accepted. The contract says comments are rejected, but the code only checks for `--`.
- **Why it matters:** no file or table access was found, but the "null counts as pass" and "templates only" claims break.
- **Fix suggested:** balanced parentheses, and reject `/*`.

### 7. The "reserve read once" promise is weak. LOW (inferred; not run, deliberately)

- **FC08 reads the reserve slice under role `loop`:** `sf/failcases.py` copies `reserve_clean.parquet` over a temp copy's `dev_clean.parquet` and runs `sf.export`. That re-scores the suite on reserve rows, outside `sf.evaluate --reserve` and without a ledger entry. FC08 has already run.
- **The guard is easy to remove:** it is just a non-empty `out/reserve-ledger.jsonl`, in a folder that roles `loop`, `evaluate` and `revise` can write.
- **The reserve days were already looked at:** PREMORTEM discloses that Jan 16–31 was profiled before the predictions, and that span includes the reserve days.

### 8. Claims the repo does not back up. LOW (checked by reading)

- `SIGNOFF.md` does not exist, although CONTRACT and PREMORTEM point to it.
- CONTRACT says every iteration re-runs the suite. The loop reuses the stored scorecard (harmless, but the text is wrong).
- `owners.json` lists `can_pause`, but no code checks who created `PAUSE`.
- CONTRACT says evaluate "uses the exported suite if it matches". The code scores the proposal and only compares `APPROVED.json`'s fingerprint. It never compares the `dbt_project/tests/` files.
- Two test assertions were changed in the implementation commit `f8b6d76`. The commit message discloses this.

### Checked and found sound

- Fault injection is deterministic and changes exactly the stated rows, for all 16 faults on both slices.
- The loop cannot end `complete` unless every dev fault is caught by a test that passes on clean dev data.
- E1–E6 hold against direct tampering.
- External file access stays off after loading.
- The `caught_by` and `cell` logic matches the contract, and the Wilson formula is correct.
- `test_symlink_out_of_out_is_blocked` briefly creates `out/_test_link` in the real project (and removes it).
