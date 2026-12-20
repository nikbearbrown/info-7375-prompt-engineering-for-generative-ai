# Controlled failure: changed-proposal fingerprint (APPROVAL.md 4.1, case N19)

The author chose this failure (APPROVAL.md 13, decision CF). Claude wrote this file. Every approval record involved is a **TEST fixture** (`fixture: true`, reviewer `TEST-FIXTURE-NOT-A-HUMAN`) and every run is in **test mode** with a **SEEDED** clock. No real approval is created, simulated or reused.

## Part 1. Prediction (written and committed before the trigger; never edited afterwards)

Written 2026-12-07, after commit 06f589e, before `js5/controlled_failure.py` existed or had run.

**What is already known (so this prediction is not blind).** The evaluation in Phase B (`output/eval/mechanism_records.jsonl`, case N19, clock 2026-12-07T20:51:40Z) already called `js5.approval.validate` in memory on the same change and observed `refused_by_gate` with failed rules `[1, 8, 9, 12]`. The two fingerprints below were computed before this file was written with `python3 -m js5.check_fingerprint` on two scratch files outside the repository (only the fingerprints were kept). What the trigger adds is the end-to-end path. It tests:

- the files on disk;
- the supervised run finding the old record through the stored fingerprint;
- the audit line;
- the fact that nothing is written;
- the independent recomputation from the saved files;
- the recovery.

### Setup

| Item | Value |
|---|---|
| Inputs | the bundled `inputs/` (Nov-30 evidence), read only |
| Spec | `APPROVAL.md` sha256 `ac583ea74b6d19d7e5fcfa3d084dce057d8981a5c05c3c9b425e2651258a3f68` |
| Build clock (SEEDED) | `2026-12-01T12:00:00Z` (43 h after the liveness run, so fresh by construction) |
| TEST approval clock | `2026-12-01T12:30:00Z` |
| Run clock | `2026-12-01T13:00:00Z` |
| Output folder | `output/controlled_failure/` only |

### Steps the trigger will take

1. Build the valid TEST proposal. It holds stripe 8224915 and stripe 8243617. Save it as `original/proposal.json`, and write a TEST record that acknowledges every flag to `approvals/<fingerprint>.json`.
2. Validate the original with its record (validation only: nothing is written and nothing is executed).
3. Copy the proposal to `changed/proposal.json`. Change posting `stripe:8243617` to id `7983456`: same title ("Machine Learning Engineer, Radar"), every other field unchanged, and the stored `fingerprint` field left at the original value.
4. Hash every file under `run/`, which is the supervised run's output folder (empty at first).
5. Run `js5.supervised_run.run` in test mode on `changed/proposal.json`, with the approvals folder from step 1. This is the attempt to reuse the original approval.
6. Hash `run/` again.
7. Recompute both fingerprints independently with `js5.check_fingerprint`, which does not import any other JS5 module.
8. Recovery: discard the changed proposal. Build a new TEST proposal from the evidence at `2026-12-01T13:30:00Z`, run it with no record for its new fingerprint, then write a new TEST record for it at `2026-12-01T13:45:00Z` and run again at `2026-12-01T14:00:00Z`.

### Predicted results

| # | Prediction |
|---|---|
| P1 | Original fingerprint `96f2e6833b3a5cb3a7733602f170a7d4c227f4441dcb3bd42374fa64398f5dc6`; validation of the original with its TEST record: `approve`, no failed rule |
| P2 | Changed proposal, recomputed fingerprint `859aa7ea595aa8ab9520f9b55015fd2769917687a2d2c9801d18e50e566a8521`; stored field still `96f2e683…` |
| P3 | The supervised run finds `approvals/96f2e683….json` (lookup by the stored fingerprint, C11) and returns **`refused_by_gate`** with failed rules **exactly `[1, 8, 9, 12]`**. Rule 1: record fingerprint differs from the recomputed one. Rule 8: `stripe:7983456` re-checks as `skip gone` (JS4 found it gone). Rule 9: acknowledgements differ for `stripe:7983456` and `stripe:8243617`. Rule 12: the record's posting list differs. Rules 0, 2, 3, 4, 5, 6, 7, 10, 11, 13, 14, 15 pass |
| P4 | `run/` before: no files. After: exactly one file, `audit.jsonl`, with exactly one line: `event: not_executed`, `written: []`, `stored_fingerprint` 96f2e683…, `recomputed_fingerprint` 859aa7ea…. No `approved_shortlist.json` |
| P5 | Independent recomputation: `check_fingerprint original/proposal.json --expect 96f2e683…` exits 0; `check_fingerprint changed/proposal.json --expect 96f2e683…` exits 1 and prints 859aa7ea…; the gate's `recomputed_fingerprint` equals the checker's for both files |
| P6 | Recovery: the new proposal holds the same two postings (8224915, 8243617; 7983456 is gone, so the gate skips it) with a fingerprint different from both above. With no record for it: `defer`, "no approval record" (the old record is not carried over). With a new TEST record: `approve`, and the TEST shortlist in `recovery/run/` gets 2 entries |
| P7 | Nothing outside `output/controlled_failure/` changes: `inputs/` hashes, `approvals/` (empty), `output/audit.jsonl` and `output/approved_shortlist.json` (absent) are the same before and after |

### Independent detection method

- `js5/check_fingerprint.py` is a second implementation of APPROVAL.md 3.2. It has its own serializer, no imports from `js5`, and is tested against the golden vector in `tests/fixtures/`. It recomputes both fingerprints from the saved files, not from the trigger's memory.
- The before and after sha256 of every file under `output/controlled_failure/run/` and the other paths in P7 are listed by the trigger and can be re-derived with `shasum -a 256`.
- `trace.json` records every step, its clock and its result. Anyone can rerun the trigger in a temporary folder (`python3 -m js5.controlled_failure --out DIR`) and compare.

**Mismatch rule.** If any observed value differs from P1–P7, the outcome section says so, keeps the prediction unchanged, and records the cause; the code is not changed to fit the prediction.

## Part 2. Outcome (added after the trigger; Part 1 above is unchanged since commit aa6a603)

**Runs.** The trigger was run twice, both times on 2026-12-07 at the real clock, after aa6a603. The first run, at about 21:03Z, called the checker in a subprocess; `tests/test_register.py` forbids `subprocess`, so I changed the trigger to call the checker's own `main()` in-process and ran it again. Both runs gave the same results. The recorded files come from the second run, at `2026-12-07T21:03:56Z` (`output/controlled_failure/trace.json`, `started_at_real_clock`). All clocks inside the run are SEEDED; every record is a TEST fixture.

| # | Predicted | Observed | Match |
|---|---|---|---|
| P1 | original `96f2e683…`, validation `approve`, no failed rule | `96f2e6833b3a5cb3a7733602f170a7d4c227f4441dcb3bd42374fa64398f5dc6`, `approve`, `[]` (trace step 2) | yes |
| P2 | changed recomputes to `859aa7ea…`, stored field kept | recomputed `859aa7ea595aa8ab9520f9b55015fd2769917687a2d2c9801d18e50e566a8521`, stored `96f2e683…` (step 5) | yes |
| P3 | `refused_by_gate`, failed exactly `[1, 8, 9, 12]`, record found through the stored fingerprint | `refused_by_gate`, `[1, 8, 9, 12]`; record `approvals/96f2e683….json`. Details: rule 1 "record 96f2e683… vs recomputed 859aa7ea…"; rule 8 "stripe:7983456 -> ('skip', 'gone')"; rule 9 "acknowledgements differ for ['stripe:7983456', 'stripe:8243617']"; rule 12 "differs: ['postings']" | yes |
| P4 | `run/` empty before; after it holds only `audit.jsonl` with one `not_executed` line, `written: []`, no shortlist | before `{}`; after `{"audit.jsonl": …}` only; 1 line, `event: not_executed`, `written: []` | yes |
| P5 | checker exit 0 for the original, exit 1 and `859aa7ea…` for the changed file; agrees with the gate | original: exit 0, `MATCH`; changed: exit 1, `859aa7ea… MISMATCH`. Rerun by hand from the shell with `python3 -m js5.check_fingerprint output/controlled_failure/{original,changed}/proposal.json --expect 96f2e683…`: the same exits and output | yes |
| P6 | the new proposal has the same 2 postings and a new fingerprint; `defer` without a record; `approve` and 2 shortlist entries with a new TEST record | new `06c3a290b15c334a5dc64e63bdc67321e42f39d9d6840c2142c85830bf3118da`, created `2026-12-01T13:30:00Z`, postings 8224915 and 8243617; no record: `defer`; new TEST record: `approve`, 2 entries in `recovery/run/approved_shortlist.json` | yes |
| P7 | nothing outside `output/controlled_failure/` changes | `outside_unchanged: true` (the hashes of `inputs/`, `approvals/`, `output/audit.jsonl` and `output/approved_shortlist.json`, before and after) | yes |

**Deviation from the plan in Part 1.** The trigger did one recovery step that Part 1 did not list. Between "no record" and "new TEST record", it copied the *old* TEST record into `recovery/approvals/` under the old file name and ran again at `2026-12-01T13:45:00Z`. The result was `defer`, "no approval record". The run looks up the new fingerprint's file, so the old approval is not carried over. The old copy was then removed before the new record was written. The check was added, not substituted, and it does not change any predicted value.

**Result.** All seven predictions held. Reusing the approval for a changed proposal, with one posting swapped for a same-titled different id, was refused before any action. The only file written was the audit line. The independent checker detected the change from the saved files. Recovery needed a new proposal and a new record; the old record did not carry over.

**Not shown by this.**

- **The approvals are fixtures.** The approval and the recovery approval are TEST fixtures. **The author has not reviewed the recovery**, and nothing here claims a human reviewed or approved anything.
- **The postings were not live.** The clock is seeded. That 8224915 and 8243617 were open on 2026-12-01 is not an observation.
- **The prediction was not blind.** The in-memory result was already known from the Phase B evaluation (Part 1 says so).

Regression test: `tests/test_controlled_failure.py` reruns the trigger into a temporary folder and checks P1–P7.
