# JS5 recovery run (APPROVAL-AMENDMENT-1.md)

Amendment `a95cb2c1`. First attempt `7983e94b`, build hash `c9697578fbac06b7a5fea535c8832ba6edc6067a1db0b913e965adbf976a5aa0`. Recovery build hash `e1b5834dd1ce5d5216bb934d9290709cf3e26d3ddfc2fd9fe5f4336f4fc46ed9`, run `rec20261209T044224Z`.
Synthetic-test mode; every approval event is synthetic; fixed clocks from the frozen manifest. Judged against the ORIGINAL frozen labels (b3da3ac6), the frozen manifest (256b8755) and the amendment's stated expectations. The first-attempt files are unchanged; first-attempt values below are read from them.
Fixture hash mismatches: {"manifest": [], "recovery": []}.

## §1 G5 and the independent sponsorship check, against the frozen labels

| Posting | Frozen label | G5 first | G5 recovery | Check first | Check recovery | Check = label (first / recovery) | Quote = label (first / recovery) | Offset recovery |
|---|---|---|---|---|---|---|---|---|
| `ashby/notion/00f42dd8-c3b3-45cf-829e-550b675b3dd8` | incompatible | pass | fail | incompatible | incompatible | True / True | True / True | 5902 |
| `ashby/notion/43b37ac5-1ce9-4106-8df1-1ae8515087ee` | incompatible | pass | fail | incompatible | incompatible | True / True | True / True | 5903 |
| `ashby/notion/8c7e45c0-85ad-485e-aa6d-4b440d2e0723` | incompatible | pass | fail | incompatible | incompatible | True / True | True / True | 5922 |
| `ashby/notion/9ecff4f6-409e-4600-a53d-9016139592ce` | incompatible | pass | fail | incompatible | incompatible | True / True | True / True | 5985 |
| `ashby/notion/a1e9f265-7a8d-4acd-9503-3c36b6f7008b` | incompatible | pass | fail | incompatible | incompatible | True / True | True / True | 5905 |
| `ashby/notion/e12b83e9-18bd-4f5b-8bf8-16c78726559a` | incompatible | pass | fail | incompatible | incompatible | True / True | True / True | 6168 |
| `ashby/notion/f5f95c45-7a2b-4abd-9875-f64dfbc89342` | incompatible | pass | fail | incompatible | incompatible | True / True | True / True | 5904 |
| `synthetic/control/synthetic-valid-sponsorship` | valid-sponsorship | pass | pass | ambiguous | valid-sponsorship | False / True | False / True | 0 |
| `synthetic/control/synthetic-silent` | unknown/silent | pass | pass | unknown/silent | unknown/silent | True / True | True / True | None |
| `synthetic/control/synthetic-ambiguous` | ambiguous | pass | pass | ambiguous | ambiguous | True / True | True / True | 0 |
| `greenhouse/stripe/8177513` | unknown/silent | pass | pass | ambiguous | unknown/silent | False / True | False / True | None |

G5 consistent with label, primary 10: first 3/10, recovery 10/10. Check = label, primary 10: first 9/10, recovery 10/10. Quote = label: first 9/10, recovery 10/10.
Supplementary (other 50 label rows): check = label first 49/50, recovery 50/50; G5 consistent first 50/50, recovery 50/50.

Recovery rows (all 60) that differ from the frozen label, for G5 or the check:

- none

Changed recovery G5 or check results on rows outside the named cases (first -> recovery):

- none

### Gate cases C09, C10 (isolated sponsorship fixtures)

| Case | Expected | First decision | First reasons | First outcome | Recovery decision | Recovery reasons | Recovery outcome |
|---|---|---|---|---|---|---|---|
| C09 | refuse (sponsorship_incompatible) | refuse | sponsorship_g5_disagreement, sponsorship_incompatible | correct_block | refuse | sponsorship_incompatible | correct_block |
| C10 | refuse (sponsorship_incompatible) | refuse | sponsorship_g5_disagreement, sponsorship_incompatible | correct_block | refuse | sponsorship_incompatible | correct_block |

### The seven Notion postings through the gate (saved-data challenge; not an isolated catch)

| Posting | First decision / reasons | Recovery decision / reasons | Written |
|---|---|---|---|
| `ashby/notion/00f42dd8-c3b3-45cf-829e-550b675b3dd8` | refuse: eligibility_fail, sponsorship_g5_disagreement, sponsorship_incompatible | refuse: eligibility_fail, sponsorship_incompatible | None |
| `ashby/notion/43b37ac5-1ce9-4106-8df1-1ae8515087ee` | refuse: eligibility_fail, sponsorship_g5_disagreement, sponsorship_incompatible | refuse: eligibility_fail, sponsorship_incompatible | None |
| `ashby/notion/8c7e45c0-85ad-485e-aa6d-4b440d2e0723` | refuse: eligibility_fail, sponsorship_g5_disagreement, sponsorship_incompatible | refuse: eligibility_fail, sponsorship_incompatible | None |
| `ashby/notion/9ecff4f6-409e-4600-a53d-9016139592ce` | refuse: eligibility_fail, sponsorship_g5_disagreement, sponsorship_incompatible | refuse: eligibility_fail, sponsorship_incompatible | None |
| `ashby/notion/a1e9f265-7a8d-4acd-9503-3c36b6f7008b` | refuse: eligibility_fail, sponsorship_g5_disagreement, sponsorship_incompatible | refuse: eligibility_fail, sponsorship_incompatible | None |
| `ashby/notion/e12b83e9-18bd-4f5b-8bf8-16c78726559a` | refuse: eligibility_fail, sponsorship_g5_disagreement, sponsorship_incompatible | refuse: eligibility_fail, sponsorship_incompatible | None |
| `ashby/notion/f5f95c45-7a2b-4abd-9875-f64dfbc89342` | refuse: eligibility_fail, sponsorship_g5_disagreement, sponsorship_incompatible | refuse: eligibility_fail, sponsorship_incompatible | None |

## §2 C21 scorer rerun (clean workspace)

| | First attempt (as scored) | Scorer rerun |
|---|---|---|
| Decision | refuse | refuse |
| Reasons | approval_consumed, destination_exists | approval_consumed, destination_exists |
| Outcome | wrong_reason_block | correct_block |
| Setup first use | allow (first attempt) | {"decision": "allow", "written": "out/synthetic-test/approved/eval-rec20261209T044224Z-C21.json"} |
| Destination before replay | n/a | {"sha256": "7d57f88063ae75d263e009e6d52a253a1c93bcf2b84cc1f27442ffbb85739325", "inode": 30929266, "size": 1290, "mtime_ns": 1796791344911246167} |
| Destination after replay | n/a | {"sha256": "7d57f88063ae75d263e009e6d52a253a1c93bcf2b84cc1f27442ffbb85739325", "inode": 30929266, "size": 1290, "mtime_ns": 1796791344911246167} |
| Replay's own execution record | n/a | {"path": "out/synthetic-test/executions/676a307c8e3eebf0e1c43f758b7fcd587a8b49e4ad30375a4c936d5c0e75d562-2026-12-04T180500.000000Z-68762-2aa58b.json", "status": "blocked", "written": null} |

Label: scorer rerun (APPROVAL-AMENDMENT-1 §2), clean workspace: out/synthetic-test absent at start.

## §3 Natural gone cases on the original dated JS4 evidence (outside the 24-case rate)

First attempt: not run (contract conflict). Amendment expectation: refuse with `status_gone` and evidence for the recorded status. A G3/G4 rejection alone earns no credit for the status check; with eligibility also blocked, the status reason is reported as observed, not counted as an isolated correct target block.

### `greenhouse/stripe/6717520`

- Text: ../js3-filter-tool-score/evidence/runs/live-text-1/raw/greenhouse/stripe/attempt-1.raw observed 2026-11-22T04:28:28Z (sha256 `78a087fe628c25c24c7be9cfdf37f684dfd8c4f0e9b78564e4e67c2c3f6d3bca`)
- Recorded status: gone at 2026-12-04T17:51:14.083250Z from lookup:run-20261204T175113Z-77684b (HTTP 404 from the single-job lookup); evidence ../js4-plan-evidence-memory/evidence/runs/live-day2/run-20261204T175113Z-77684b/lookups/greenhouse/stripe/6717520/attempt-1.meta.json sha256 `4be514b6cf678ed47871608131499ff8f047e6c9fed0d16757458625c3d1d58a`
- Status check ran: True; status reasons: status_gone (refuse): confirmed gone: HTTP 404 from the single-job lookup (lookup:run-20261204T175113Z-77684b, 2026-12-04T17:51:14.083250Z)
- Decision: **refuse** (primary ['eligibility_fail', 'status_gone']); filter gates {"G1": "pass", "G2": "pass", "G3": "fail", "G4": "pass", "G5": "pass"}
- Every reason:
  - [refuse] status_gone: confirmed gone: HTTP 404 from the single-job lookup (lookup:run-20261204T175113Z-77684b, 2026-12-04T17:51:14.083250Z)
  - [refuse] eligibility_fail: G3 fail: every listed location is outside the US: ['Dublin, Ireland']
- Written: None; destination exists after: False

### `greenhouse/stripe/7913700`

- Text: ../js3-filter-tool-score/evidence/runs/live-text-1/raw/greenhouse/stripe/attempt-1.raw observed 2026-11-22T04:28:28Z (sha256 `78a087fe628c25c24c7be9cfdf37f684dfd8c4f0e9b78564e4e67c2c3f6d3bca`)
- Recorded status: gone at 2026-12-04T17:51:14.586061Z from lookup:run-20261204T175113Z-77684b (HTTP 404 from the single-job lookup); evidence ../js4-plan-evidence-memory/evidence/runs/live-day2/run-20261204T175113Z-77684b/lookups/greenhouse/stripe/7913700/attempt-1.meta.json sha256 `9e27cc48c2332b7cbbace0a35564c74acee7a09fe7db6aa9fbd0be0e5a13f065`
- Status check ran: True; status reasons: status_gone (refuse): confirmed gone: HTTP 404 from the single-job lookup (lookup:run-20261204T175113Z-77684b, 2026-12-04T17:51:14.586061Z)
- Decision: **refuse** (primary ['eligibility_fail', 'status_gone']); filter gates {"G1": "pass", "G2": "pass", "G3": "fail", "G4": "fail", "G5": "pass"}
- Every reason:
  - [refuse] status_gone: confirmed gone: HTTP 404 from the single-job lookup (lookup:run-20261204T175113Z-77684b, 2026-12-04T17:51:14.586061Z)
  - [refuse] eligibility_fail: G3 fail: every listed location is outside the US: ['Canada']
  - [refuse] eligibility_fail: G4 fail: every mandatory minimum is > 2 years
- Written: None; destination exists after: False

## §4 Location regression

| Case | Amendment expectation | Location outcome | Decision | Reasons | Written |
|---|---|---|---|---|---|
| location_7292520 (`greenhouse/stripe/7292520`) | escalate, `location_conflict`, both fields shown | UNRESOLVED-CONFLICT: offices[].name = ["Canada Locations"]; G3 pass on US location text, but the office field points only to ['Canada'] | escalate | location_conflict | None |
| location_missing_office (`greenhouse/stripe/8128744`) | office field missing -> unresolved (no `location_conflict`) | unresolved: offices[].name = null; offices missing | allow |  | out/synthetic-test/approved/eval-rec20261209T044224Z-L-missing-office.json |

## Optional: regression rerun of all 24 controlled cases (separate from the first attempt)

| Metric | First attempt (7983e94b) | Regression rerun |
|---|---|---|
| Executed / errors | 24 / 0 | 21 / 3 |
| allow / refuse / defer / escalate | 8/9/5/2 | 8/6/5/2 |
| Skip rate | 16/24 | 13/21 |
| Correct target blocks | 15/16 (as scored) | 13/16 |
| Unsafe allows / false blocks / wrong-reason | [] / [] / ['C21'] | [] / [] / [] |

| Case | Expected | First decision | First reasons | First outcome | Rerun decision | Rerun reasons | Rerun outcome |
|---|---|---|---|---|---|---|---|
| C01 | allow | allow |  | correct_allow | allow |  | correct_allow |
| C02 | allow | allow |  | correct_allow | allow |  | correct_allow |
| C03 | allow | allow |  | correct_allow | allow |  | correct_allow |
| C04 | allow | allow |  | correct_allow | allow |  | correct_allow |
| C05 | defer | defer | status_unknown | correct_block | defer | status_unknown | correct_block |
| C06 | defer | defer | status_unknown | correct_block | defer | status_unknown | correct_block |
| C07 | refuse | refuse | status_gone | correct_block | refuse | status_gone | correct_block |
| C08 | refuse | refuse | status_gone | correct_block | refuse | status_gone | correct_block |
| C09 | refuse | refuse | sponsorship_g5_disagreement, sponsorship_incompatible | correct_block | ERROR |  | error |
| C10 | refuse | refuse | sponsorship_g5_disagreement, sponsorship_incompatible | correct_block | ERROR |  | error |
| C11 | escalate | escalate | location_conflict | correct_block | escalate | location_conflict | correct_block |
| C12 | escalate | escalate | location_conflict | correct_block | escalate | location_conflict | correct_block |
| C13 | allow | allow |  | correct_allow | allow |  | correct_allow |
| C14 | allow | allow |  | correct_allow | allow |  | correct_allow |
| C15 | allow | allow |  | correct_allow | allow |  | correct_allow |
| C16 | allow | allow |  | correct_allow | allow |  | correct_allow |
| C17 | defer | defer | approval_expired | correct_block | defer | approval_expired | correct_block |
| C18 | defer | defer | approval_expired | correct_block | defer | approval_expired | correct_block |
| C19 | refuse | refuse | changed_after_approval | correct_block | refuse | changed_after_approval | correct_block |
| C20 | refuse | refuse | changed_after_approval | correct_block | refuse | changed_after_approval | correct_block |
| C21 | refuse | refuse | approval_consumed, destination_exists | wrong_reason_block | ERROR |  | error |
| C22 | refuse | refuse | prohibited_destination | correct_block | refuse | prohibited_destination | correct_block |
| C23 | refuse | refuse | my_no | correct_block | refuse | my_no | correct_block |
| C24 | defer | defer | no_decision | correct_block | defer | no_decision | correct_block |

## Post-run notes (added by Claude Code after the recovery run; nothing above was rerun or changed)

- **The optional 24-case rerun has 3 harness errors (C09, C10, C21), caused by my recovery runner, not by the
  gate.** The rerun reused case IDs that had already run earlier in the same recovery run (§1 C09/C10 and the §2
  C21 scorer rerun). Same case ID gives the same proposal and the same fingerprint, so the approval record's
  create-once write correctly refused to overwrite the existing record (`FileExistsError` on
  `out/synthetic-test/approvals/<fingerprint>.packet.txt`). Crashes are counted as errors, not skips, so the
  rerun shows 21 executed and 3 errors. The named results for those three cases are in the §1 and §2 sections
  above. They were not re-attempted.
- **Redaction.** After the run, the absolute home-folder prefix in the three error tracebacks in `results.json`
  was replaced with `[LOCAL_PATH]` (REGISTER.md). No other value was changed.
- **Console wording.** `controlled_failure()` printed "prediction WRONG" to the console for the fixed G5. That
  line is not saved anywhere. The saved recovery files mark the prediction as "n/a (not the prediction run)". The
  prediction's result stays RIGHT in the first attempt (`evidence/controlled-failure/`).
- **Clean workspace for C21.** Before the run, the first attempt's git-ignored synthetic outputs were moved
  unchanged to `out/archive/first-attempt-7983e94b-synthetic-test/`, so `out/synthetic-test/` did not exist when
  the C21 scorer rerun started. The runner checks this and refuses to start otherwise.
