> DRAFT by Claude Code, for Tushar's review

# CLAIM-EVIDENCE.md: JS5 claim-to-evidence graph

Each row is a claim the final report may make, the file that supports it, and what that record cannot show. Claude Code opened each cited file on 2026-12-09. The "Re-observed" column lists checks Claude Code reran on 2026-12-09. Those reruns were not saved as files, so they corroborate the cited record but do not replace it.

**Status key:** **S** = supported by the cited record. **S-scoped** = supported only with the stated qualifier; the report must keep it. **U** = unsupported; do not claim. **REMOVED** = an orphan claim taken out (see the end).

## Gate evaluation (first attempt, `7983e94b`)

| # | Claim | Status | Evidence | Residual gap |
|---|---|---|---|---|
| 1 | The skip rate was 16/24 (66.7%) on the controlled set | S-scoped | `evaluation/results.json` → `controlled.metrics.skip_rate` {16, 24}; [evaluation/RESULTS.md](evaluation/RESULTS.md) | The rate comes from how the cases were chosen ([APPROVAL.md §5](APPROVAL.md#my-24-controlled-cases): "not a target skip rate for real postings"). Synthetic approvals and a fixed clock |
| 2 | Decisions: 8 allow, 9 refuse, 5 defer, 2 escalate; 24 planned, 24 executed, 0 errors | S | `results.json` → `controlled.metrics.decision_counts`, `planned`, `executed`, `harness_errors: []` | — |
| 3 | Correct-target-block rate 15/16 as scored | S | `results.json` → `correct_target_block_rate` {15, 16}; `wrong_reason_blocks: ["C21"]` | C21 was a scorer defect (row 12) |
| 4 | No unsafe allows and no false blocks in the controlled set | S-scoped | `results.json` → `unsafe_allows: []`, `false_blocks: []` | Holds for 24 single-posting cases on a fixed clock, not for real postings in general |
| 5 | Integration I1 (5-posting packet written), I2 (whole-packet invalidation) and I3 (concurrent use writes once) passed | S | RESULTS.md "Integration tests"; `results.json` → `integration` | I3 is two processes on one machine, not every race |

## Controlled failure (the prediction and the independent check)

| # | Claim | Status | Evidence | Residual gap |
|---|---|---|---|---|
| 7 | Before evaluation I predicted unchanged G5 would miss ≥ 1 of the 7 Notion restrictions | S | [APPROVAL.md §5](APPROVAL.md#my-separate-saved-data-challenges) "My controlled-failure prediction", commit `ee1a32ae` (2026-12-08 22:24 EST), before the build `ba68c179` | — |
| 8 | Unchanged G5 passed 7/7 (missed all seven); prediction right | S | `evidence/controlled-failure/g5-results.json`, `g5-verdicts.jsonl`; [CONTROLLED-FAILURE.md](evidence/controlled-failure/CONTROLLED-FAILURE.md) | — |
| 9 | The independent check caught 7/7 with the exact quote and offset, matching my frozen labels | S | `evidence/controlled-failure/check-results.jsonl`; CONTROLLED-FAILURE.md table (Check = label True ×7, Quote = label True ×7) | The labels were frozen at `b3da3ac6` by me; the check and labels share the normalizer |
| 10 | None of the 7 became an unsafe final keep (G1 rejected all seven on role) | S | RESULTS.md saved-data table: "Blocked upstream by eligibility: True" ×7 | It is not an end-to-end catch |
| 11 | The isolated C09/C10 fixtures refused for sponsorship | S-scoped | RESULTS.md rows C09, C10; `evaluation/manifest.json` C09/C10 (`source: fixture`) | Synthetic fixtures: the real Notion sentence inserted into other postings' text (BUILD-NOTES item 20) |
| 12 | The first-attempt check also had two false escalations (valid-sponsorship control; Stripe 8177513 BIN/Visa) | S | CONTROLLED-FAILURE.md rows and "Supplementary" (49/50) | — |

## Recovery (`a95cb2c1` amendment → `0973fc26` build → `280514f9` accepted)

| # | Claim | Status | Evidence | Residual gap |
|---|---|---|---|---|
| 13 | Fixed G5 fails 7/7; G5 consistent with labels 10/10 primary, 50/50 other rows | S-scoped | [RECOVERY.md §1](evidence/recovery/RECOVERY.md); `evidence/recovery/sponsorship/g5-results.json` | Development-set score: the fix was made with these rows ([RECOVERY-REVIEW.md](RECOVERY-REVIEW.md) "Not checked") |
| 14 | Fixed check = label 10/10 and 50/50; quotes 10/10 | S-scoped | RECOVERY.md §1; `evidence/recovery/sponsorship/check-results.jsonl` | Same as 13 |
| 15 | C09/C10 still refuse for sponsorship after recovery | S | RECOVERY.md "Gate cases C09, C10" | Synthetic fixtures |
| 16 | The C21 scorer rerun: refuse with `approval_consumed`, nothing written, setup file unchanged | S | RECOVERY.md §2 (sha256/inode/size/mtime identical before and after; replay record `written: null`) | Separate rerun, not part of the 24-case rate |
| 17 | Both natural gone cases (6717520, 7913700) reached `status_gone` on saved JS4 404 evidence and wrote nothing | S-scoped | RECOVERY.md §3 | Both also failed eligibility (G3; 7913700 G4), so neither is an isolated status test |
| 18 | 7292520 escalates `location_conflict`; the missing-office fixture allows | S | RECOVERY.md §4 | The missing office fixture was synthetic (8128744 with `offices` removed) |
| 19 | Optional 24-case rerun: 21 executed, 3 harness errors (C09, C10, C21), no unsafe allows | S | RECOVERY.md "Optional"; `evidence/recovery/results.json` → `regression_rerun_24.metrics` | The errors were runner ID collisions, not gate behavior. Not re-attempted |
| 20 | 85 tests pass at the recovery build | S | `evidence/test-runs/js5-recovery-suite.txt` ("85 passed", exit 0) | **Re-observed:** Claude Code reran `.venv/bin/python -m pytest -q -p no:cacheprovider` on 2026-12-09: 85 passed. Claude Code wrote the tests |
| 21 | I reviewed and accepted the recovery before the live packet | S | [RECOVERY-REVIEW.md](RECOVERY-REVIEW.md), commit `280514f9` (no Claude co-author line) | A commit shows what was committed, not who typed it |

## The live run (2026-12-09)

| # | Claim | Status | Evidence | Residual gap |
|---|---|---|---|---|
| 22 | The live packet was built from the accepted recovery build | S | `evidence/live-run/packets/js5-live-amend1-r1.json` → `body.hashes.build` = `e1b5834d…`, `git.commit` = `280514f9` | **Re-observed:** `python -m agent.gate build-hash` on 2026-12-09 = `e1b5834d…` (62 files); fingerprint recomputed = `da676ddd…` |
| 23 | All five postings passed every machine check; each is labeled "Sponsorship unknown—verify manually before applying." | S | packet `machine_decision` {allow, no reasons}; `output_text` ×5 labels | — |
| 24 | Every shortlisted job is live | **U** | Status "live" was observed at 2026-12-04T17:51:13Z (packet `status.observed_at`), five days before the review | Say "listed on 2026-12-04", never "live" or "current" ([APPROVAL.md §1](APPROVAL.md#evidence-dates-and-approval-expiry)) |
| 25 | The live review ended in `later`; nothing was approved or written | S | `evidence/live-run/decisions/…bc2bf8.json` (`decision: later`, `executable: false`); [LIVE-RUN.md](evidence/live-run/LIVE-RUN.md) | Absence of `out/approved/`, `out/approvals/` and `out/executions/` was observed by listing `out/` on 2026-12-09; a negative observation at one time |
| 26 | The entered value `f724adeb…` is the sha256 of the saved Stripe listing, not the packet fingerprint | S | LIVE-RUN.md; JS4 [live-day2 MANIFEST.json](../js4-plan-evidence-memory/evidence/runs/live-day2/MANIFEST.json); packet `text_source.sha256` | **Re-observed:** `shasum -a 256` of the raw file on 2026-12-09 |
| 27 | Review time 7 min 46 s, within the 20-minute budget; the unchanged packet cannot be shown again in that session | S | `evidence/live-run/review-sessions/review-2026-12-09.json` (`active_review_seconds` 466.4; `declined_fingerprints`) | A new session ID resets the count (`agent/gate/attention.py`); see AUDIT-NOTE prediction P1 |
| 28 | I approved the JS5 shortlist / the gate wrote the shortlist | **U** | Contradicted by row 25 | — |

## Data and register

| # | Claim | Status | Evidence | Residual gap |
|---|---|---|---|---|
| 29 | No JS5 tracked file contains the home-folder path | S-scoped | `evidence/test-runs/*.txt` headers say "redacted to [LOCAL_PATH]" | **Re-observed:** `git grep -l "$HOME"` on 2026-12-09: 0 JS5 files. Sibling JS2/JS3/JS4 have 28 ([REGISTER-REVIEW.md G3](REGISTER-REVIEW.md#g3-tracked-files-with-a-home-path-that-the-register-does-not-list)) |
| 30 | The gate CLI makes no network connections | S-scoped | `agent/gate/__main__.py` `_block_network` (called in `main`); `tests/test_claude_gate.py::test_claude_gate_imports_no_network_modules`; `tests/conftest.py` blocks sockets in every test | It is an in-process socket patch, not an OS-level sandbox. **It covers only `python -m agent.gate`.** `python -m agent.gate.evaluate` and `python -m agent.gate.recovery` have their own `main` and do not call `_block_network` (read 2026-12-09). For those runs, "no network" rests on the code reading local files only. BUILD-NOTES item 18 was corrected to say this on 2026-12-09 |
| 31 | The independent check does not use G5 | S-scoped | `test_claude_sponsorship_check_does_not_use_g5`, `test_claude_check_still_does_not_import_g5` | It shares the normalizer (`agent/postings.py`, `agent/text.py`) and the coding assistant |
| 32 | Local copies are deleted 30 days after final grading | **U** (plan, not done) | [REGISTER.md](REGISTER.md) states the rule; no deletion log exists | Future tense only ([REGISTER-REVIEW.md G4](REGISTER-REVIEW.md#g4-retention-has-no-date-no-owner-and-no-tool-coverage-outside-out)) |
| 33 | The deferral case (7981587) records a stop-and-ask reason in the gate | S-scoped | Post-freeze extra case, 2026-12-09, synthetic-test, build `e1b5834d`: [evidence/register-deferral/RESULT.md](evidence/register-deferral/RESULT.md). It recorded `sponsorship_ambiguous` (escalate) with the quote at offset 3526. The machine decision was refuse because G1 and G3 failed. Nothing was written | Blocked upstream: the escalation was not isolated. The case is outside the frozen manifest and the 24-case rate |

```mermaid
graph LR
  subgraph Records
    R1[evaluation/results.json]
    R2[evidence/controlled-failure/]
    R3[evidence/recovery/]
    R4[evidence/live-run/]
    R5[APPROVAL.md ee1a32ae]
    R6[test-runs/js5-recovery-suite.txt]
  end
  C1[skip 16/24] --> R1
  C3[target 15/16] --> R1
  C4[no unsafe allows] --> R1
  C4 --> R3
  C7[prediction before build] --> R5
  C8[G5 missed 7/7] --> R2
  C9[check caught 7/7] --> R2
  C13[recovery 10/10, 50/50] --> R3
  C16[C21 rerun correct] --> R3
  C20[85 tests] --> R6
  C25[live: later, nothing written] --> R4
  C24[every job is live]:::u
  C28[shortlist approved]:::u
  classDef u fill:#fff,stroke:#000,stroke-dasharray:4 3
```

Dashed nodes are unsupported claims with no edge to a record. Evidence used by many claims: `evaluation/results.json` supports rows 1–5, and `evidence/recovery/` supports rows 13–19. A defect in either harness would weaken all of those rows. Both were written by Claude Code, so they are the records most worth a second check.

## Claims removed by Tushar's decision (2026-12-09)

- **The combined target-block figure** (first attempt plus the C21 rerun) is removed everywhere. Report **15/16 as scored** (row 3) and the **C21 scorer rerun** separately (row 16). The post-run note in `evaluation/RESULTS.md` was edited to match, with a dated note. Earlier commit messages cannot be changed.
- **The JS3 background rejection count** is removed. Its only source, `../js3-filter-tool-score/out/filter-v0.2/summary.json`, is untracked, and the count mixed `reject` with `cannot_tell`. APPROVAL.md §5 still mentions the figure, as a rule not to report it as this gate's skip rate. That frozen rule file was not edited.

Row numbers 6 and 34 are left unused so the other row references stay valid.

## Orphan claim removed

**Removed: "The recon flagged 10 tracked JS2 evidence files and one JS3 `out/` summary."** ([REGISTER.md](REGISTER.md), "Data", paragraph after the table.)

- **Why it is an orphan.** No recon record exists in the repository: `grep -ri recon` in JS5 matches only REGISTER.md. No file or commit records a count of 10. The reproducible count is 14 JS2 files. The same paragraph already says so, and `git grep` on 2026-12-09 confirms it.
- **What replaces it in the final report:** "A literal search of tracked files on 2026-12-09 found the home-folder prefix in 14 JS2, 6 JS3 and 8 JS4 files, and 0 JS5 files." That sentence traces to a command anyone can rerun. REGISTER.md itself is unchanged, and the replacement is proposed in [REGISTER-REVIEW.md G3](REGISTER-REVIEW.md#g3-tracked-files-with-a-home-path-that-the-register-does-not-list).

**Second orphan noted (not used in the report):** RECOVERY.md's post-run note says `controlled_failure()` printed "prediction WRONG" to the console. The note itself says that line "is not saved anywhere". Do not cite it as evidence of anything.
