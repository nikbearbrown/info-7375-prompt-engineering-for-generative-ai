# Audit round 2: the reviewer's findings, as returned

- **Reviewer:** a Claude subagent (Opus 5.5) with a fresh context, launched 2026-12-13 after Atharva's predictions were committed (`865d432`). It was given only the commit to review (`7e84694`, with the tests and oracles from `29efd5a`), the contract and the README claims. It was told not to read `review/`, FRICTIONAL.md, AUDIT_NOTE.md, PREMORTEM.md or the reserve slice.
- **Its repro scripts and their outputs** are in [repro/](repro/), copied from the reviewer's scratch folder. The only change: the absolute project path in each script was replaced by `Path(__file__).resolve().parents[3]`, so the scripts run from a clone.
- **Below is the report exactly as returned, word for word.** No fix had been made when it was saved.

---

# Review of 7e84694 (with the oracles and tests from 29efd5a)

Repro folder: `/private/tmp/claude-501/s/006182476641/scratchpad/round2-repro/`. Each script there has a matching `*_output.txt` with what it printed. Nothing was written into the project: `git status` was clean afterwards. I never touched the reserve slice or ran `--reserve`, and I did not read `review/`, FRICTIONAL.md, AUDIT_NOTE.md or PREMORTEM.md.

**Overall:** the oracles, the detectability check and the committed numbers hold up. Every problem I found is in the `--baseline` path or in how a verdict is computed or labelled. None of them changes the v2 result that was reported.

## Findings

**1. HIGH: an invalid `--baseline` can use up the once-only reserve read and write no result.** `sf/evaluate.py:210-222` and `:103-106`.
- **What's wrong:** `main()` only parses the baseline JSON before it writes the reserve ledger. The specs are checked later, inside `evaluate()` (`SP.validate`, line 105), after the ledger line is already written (line 220).
- **Failing scenario:** run `python -m sf.evaluate out/<run> --reserve --baseline suites/atharva.json` where one spec has a typo, such as a column that doesn't exist.
  - The ledger gets its line, then `SpecError` stops the run before `result.json` or `report.md` is written.
  - Every later `--reserve` run is refused ("already read"), so the project's single reserve evaluation is gone with nothing to show for it.
- **Reproduced in part.** `r2_baseline_report.py`, section C, used held-out data only. It shows an invalid baseline is rejected only after all the main cells, and the extra seeds, have been scored: `raised SpecError column 'nope' is not a column of the table after 0.60s`. The ledger ordering is read from the code. I could not run it, because `--reserve` is forbidden.

**2. MEDIUM: duplicate test ids in `--baseline` are accepted and give a wrong count and a wrong verdict.** `sf/evaluate.py:56` (`rows` is keyed by test id) and `:103-106` (no uniqueness check on the baseline).
- **What's wrong:** two baseline tests with the same id share one scores entry, so the later test's counts overwrite the earlier one's. The main suite is protected by the proposal checks (E7); the baseline path is not.
- **Reproduced:** `r2_baseline_report.py`, section A, with baseline `[{"id":"x", range trip_distance max 1000}, {"id":"x", not_null fare_amount}]`:
  - The first test on its own catches H03 (1/8).
  - With both present, H03 shows as not caught, the baseline scores 0/8, and `suite_size` is 2 while `counts` has one key.
  - The report says `generated 1/8 vs baseline 0/8: **met**` and its H03 row shows `baseline caught: no`.
- The same collapse is why `_cellrow` (line 112) divides by `len(c['counts'])` rather than by suite size. That denominator is only wrong when ids repeat.

**3. MEDIUM: an empty baseline is accepted and the target "no worse than the person-written suite" is reported as met.** `sf/evaluate.py:212, 136-139`.
- **What's wrong:** `--baseline` with `[]`, or `{"tests": []}`, is not refused. Its false-alarm rate is `None`, and the comparison is caught counts only (`>=`).
- **Reproduced:** `r2_baseline_report.py`, section B, printed `generated 1/8 vs baseline 0/8: **met**`.
- **Related, reasoned only:** nothing checks that the baseline was written by a person. Any JSON list of specs inside the project passes `check_read`, including a suite the loop generated under `out/`. The result records only the file path, not a hash, so a later reader can't tell which baseline was compared.

**4. MEDIUM: the false-alarm target can be met by adding tests that never fail.** `sf/evaluate.py:74` and `:134-135`.
- **What's wrong:** the rate is noisy tests ÷ suite size. That matches CONTRACT.md ("noisy tests divided by suite size"), but under that denominator the 5% target says little: adding trivial tests lowers it.
- **Reproduced:** `r2_baseline_report.py`, section E. The v2 suite plus 53 `not_null tpep_pickup_datetime` tests gives `At most 5% clean false alarms: **5% (3/60 tests), met**`, with the same 3 noisy tests and the same 1/8 caught.
- The report gives the denominator but not this caveat.

**5. LOW: the false-alarm percentage is rounded to a whole number, so the display can contradict the verdict.** `sf/evaluate.py:134`.
- **Reproduced:** `r2_baseline_report.py`, section D. With 1 noisy test out of 19 the report prints `**5% (1/19 tests), NOT met**`: 5.26% is shown as "5%" next to "NOT met".
- The same rounding gives "12%" for 1/8 (12.5%), which CONTROLLED_FAILURE.md repeats.

**6. LOW: the catch target is labelled "15/18" but applied to 8 held-out faults.** `sf/evaluate.py:32, 132-133`.
- **What's wrong:** the catalogue has 16 faults, not 18. On 8 faults the 83.3% threshold really means 7/8 (87.5%), stricter than the label suggests. The report never says this. The verdict on the 1/8 result is unaffected. Reasoned only.

**7. LOW: the per-fault seed counts mix the tuned dev cell with the held-out cell, unlabelled.** `sf/evaluate.py:93, 98-100, 150-151`.
- **What's wrong:** D01–D08 are counted from "dev faults on dev" (the cell the report calls "not evidence"), and H01–H08 from the held-out cell. Both appear in one line, e.g. "D01 10/10 … H03 10/10", with no label. Seen in the committed `report.md`.

**8. LOW: detectability is computed for seeds 1..N-1 and then thrown away.** `sf/evaluate.py:95` (via `cell()` line 66).
- **What's wrong:** only seed-0 detectability is reported, and the per-seed catch counts are not tied to it. So "all 16 detectable" is shown only for the catalogue seeds.
- **No current impact (verified):** `r1_oracles_seeds.py` shows every fault detectable on every seed 0–9, on dev and on held-out (`all_det=True` everywhere).

**9. LOW: `sf.explain`'s example row is not guaranteed to be one the oracle or a test flags.** `sf/explain.py:47-48`.
- **What's wrong:** it shows the first changed row by `_rid`, under the heading "the check that fails".
- **Reproduced:** `r2_baseline_report.py`, section G. For D08 on held-out with reseeded faults, seeds 2, 7 and 8 pick a row such as `8.6 -> 860.0`, which `o_d08` (fare > 1000) does not flag. With the catalogue seed (what `explain.md` uses), the rows shown happen to be flagged, so the committed `explain.md` is fine.
- **Reasoned only:** if no row changed, `fetchone()[0]` raises a TypeError.

**10. LOW: `report()` crashes on an empty suite.** `sf/evaluate.py:134`.
- **Reproduced:** `r5_empty_suite.py` printed `TypeError unsupported format string passed to NoneType.__format__`, from formatting `false_alarm_rate=None` with `:.0%`.

**11. LOW: several tests check less than their names say.** `tests/test_film_feedback.py`.
- **`test_report_states_pitch_targets` (line 77):** asserts "fault by fault". That string is always in the report, from the heading "Held-out faults on … data, fault by fault". Reproduced in `r2`, section F: it is present with no baseline, while "baseline caught" is absent. The test checks neither the baseline column nor any met/NOT met verdict.
- **`test_baseline_compared_fault_by_fault`:** checks only that dict keys exist, not the comparison or the verdict.
- **`test_seed_spread_…`:** checks the list length and that seed 0 matches. It would pass if reseeding changed nothing.
  - `test_seed_zero_…` only checks that the `seed` field differs. Its third assert, `reseeded(f,3) == reseeded(f,3)`, can never fail.
  - I verified separately that reseeding does change the faulted tables (`r1`: 10 distinct table digests per fault).
- **`test_every_fault_is_detectable_on_dev`:** true to its name. Nothing tests held-out detectability, which is the cell that matters (I checked it myself in `r1`).

## Checked and sound
- **Oracles (verified, `r1_oracles_seeds.py`):** every oracle passes on clean dev and clean held-out data and fails on the faulted copy, on all 10 seeds.
  - For every fault except D08 and H07, the faulted failing count equals exactly the number of changed rows, so each oracle catches its own fault and nothing else.
  - D08 flags 9–23 of 30 rows. That is still detectable, because rows with small fares stay under 1000 after ×100.
  - D03 uses `error_if 5` with a clean count of 1 on dev and 0 on held-out.
  - H07 checks `row_count min 4500` against 5000 → 3000 rows.
- **`detectable()` (code read):** re-applies the fault with the same seed into the same table. That is deterministic, so it does not disturb the scores already taken. The inequality `clean <= error_if < faulted` is correct.
- **Committed outputs match the code (verified):** re-running `evaluate(seeds=10)` reproduces the committed `out/run-20261214-heuristic-v2/eval/report.md` byte for byte (`r3_rerun_seeds10.py`), and re-running explain reproduces `explain.md` byte for byte (`r4_rerun_explain.py`).
- **Doc claims (verified):** the README and CONTROLLED_FAILURE.md claims hold against those runs: 16/16 detectable; 7/8, 4/8, 1/8 on every seed; 3/7 false alarms (43%); targets NOT met.
  - "Which rows a fault touches does not matter" is consistent with `r1`.
  - "Byte-identical proposal / not re-tuned" is a process claim I can't check.
- **Isolation (code read):**
  - Role `loop` cannot read `faults/oracles.json` (tested, and true per `LOOP_READ`).
  - evaluate and explain write only through `guarded_write` under `out/`.
  - The `claude` proposer runs with `--tools ""`, so the held-out details in `explain.md` and `report.md` are not reachable by the loop.
- **Table names:** the seed and baseline prefixes (`dds{k}`, `ddb0`, …) cannot collide.
- **Tests:** 44/44 pass.

## Could not check
- Behaviour with `--reserve`, including the ledger ordering in finding 1 (forbidden to run).
- Whether the oracle thresholds were chosen without looking at held-out data (process claim).
- What the October pitch film actually meant by "5% clean false alarms": I compared against CONTRACT.md's definition.
