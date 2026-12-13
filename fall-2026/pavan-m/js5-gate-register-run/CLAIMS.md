# CLAIMS.md

| ID | Claim | Status | Record (file) | Note |
|---|---|---|---|---|
| C1 | The run skip rate was 98.3% (1300/1322). | Supported | `evidence/gate/eval_2026-12-12T172524.md` | The evaluation summary reports 1300 skipped out of 1322, or 98.3%. |
| C2 | Removing S04 and S09 changed the proposal fingerprint (22 postings to 20). | Supported | `evidence/gate/fingerprints_2026-12-12T172524.json` | The original and revised SHA-256 fingerprints differ. |
| C3 | The gate returned `NOT_YET` for the Dec 12 proposal. | Supported | `evidence/gate/gate_2026-12-12T172524_2026-12-12T233451.json` | The recorded verdict is `NOT_YET`, because source-level liveness was not verified and no approval record existed. |
| C4 | The embarrassment set had 13 of 15 cases skipped, with 2 skipped for the intended reason. | Supported | `evidence/gate/eval_2026-12-12T172524.md` | The other 11 skipped cases were rejected for a different reason. |
| C5 | S04 and S09 were false KEEP results. | Supported | `evidence/gate/eval_2026-12-12T172524.md` | Both were marked KEEP even though the expected decision was NO. |
| C6 | The controlled failure was caught: 5 Glean KEEP postings were eligible, but 0 liveness requests were sent. | Supported | `evidence/controlled_failure/trigger_check.json` | The independent check returned `FAILURE CAUGHT`. |
| C7 | The recovery run sent 2 liveness requests, and both checked postings were supported as live. | Supported | `evidence/controlled_failure/recovery_check.json` | The check records 2 requests. `evidence/controlled_failure/recovery_run_output.txt` records HTTP 200 for both checked Glean KEEP postings. |
| C8 | The Glean endpoint was re-validated on Dec 13 and produced usable 404/200 results. | Supported | `evidence/js4/liveness_endpoint_validation_gleanwork.json` | The known-gone posting returned 404 and the listed posting returned 200; `usable` is true. |
| C9 | The prediction was committed before the controlled trigger. | Supported | `evidence/controlled_failure/commit_order.txt` | Git commit timestamps show prediction commit `09249e31` at 00:41, before trigger commit `fbb0221b` at 11:24 on Dec 13. |
| C10 | All 100 tests passed. | Supported | `evidence/test_run.txt` | The record says `100 passed in 0.17s`. It was created on Dec 13, after the build. |
| C11 | Every shortlisted job is live. | Removed | `evidence/controlled_failure/recovery_check.json` | This claim is too broad. Only 2 of the 20 shortlisted postings were checked at the source; 3 Glean KEEP postings were not checked, and the 15 OpenAI postings use same-source checking. The automated check's `found` result was a false positive: it matched `20` inside a date in the record. A text match does not prove that every posting is live. |
| C12 | No posting was approved. | Supported | `evidence/gate/gate_2026-12-12T172524_2026-12-12T233451.json` | The gate record has `approval_file: null` and `approval_record: null`. |

**Replacement claim:** On Dec 13, 2 of the 20 shortlisted postings were confirmed live at the source. The remaining 18 were not independently confirmed as live.