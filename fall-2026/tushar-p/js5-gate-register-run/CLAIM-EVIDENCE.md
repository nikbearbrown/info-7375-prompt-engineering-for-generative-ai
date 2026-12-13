> Drafted by Claude Code on 2026-12-09; reviewed and accepted by Tushar Patel on 2026-12-10.

# CLAIM-EVIDENCE.md: JS5 claim-to-evidence graph

Each row is a claim the final report may make, the file that supports it, and what that record cannot show. Claude Code opened each cited file on 2026-12-09. Rows 35–43 were added after the review [REVIEW-2026-12-09](evidence/review/REVIEW-2026-12-09.md) for the post-freeze runs. Row 44 was added on 2026-12-11 after the pre-submission audit. The "Re-observed" column lists checks Claude Code reran on 2026-12-09. Those reruns were not saved as files, so they corroborate the cited record but do not replace it.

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
| 9 | The independent check caught 7/7 with the exact quote and offset, matching my frozen labels | S | `evidence/controlled-failure/check-results.jsonl`; CONTROLLED-FAILURE.md table (Check = label True ×7, Quote = label True ×7) | The labels were frozen at `b3da3ac6` by me; the check and labels share the normalizer. **The check was written (23:12, `ba68c179`) after the evidence sheet had already shown G5 = pass on all seven, with the exact sentence (22:27 file time, `3f16e448`).** It matches the sentence it was built for; it is not a blind catch ([CONTROLLED-FAILURE.md, post-review note](evidence/controlled-failure/CONTROLLED-FAILURE.md#post-review-note-2026-12-09-after-review-2026-12-09-f03-and-f16)) |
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
| 21 | I reviewed and accepted the recovery before the live packet | S-scoped | [RECOVERY-REVIEW.md](RECOVERY-REVIEW.md), commit `280514f9` (2026-12-08 23:55, before the live packet 2026-12-09 17:43Z); Tushar's statement on 2026-12-09 that he wrote it ([SOURCES.md](SOURCES.md)) | A missing co-author line does not show who typed it: `b3da3ac6` (no co-author) and `3f16e448` (co-authored) share the commit second 22:40:08. The file was written about 10 minutes after RECOVERY.md and names no code it read (REVIEW F11) |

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
| 31 | The independent check does not use G5 | S-scoped | `test_claude_sponsorship_check_does_not_use_g5`, `test_claude_check_still_does_not_import_g5` | It shares the normalizer (`agent/postings.py`, `agent/text.py`) and the coding assistant. Also (REVIEW F04): the labels' sentences came from `agent.filter.sentences`, G5's module; G5 and the check were fixed together on the same rows; `compare_with_g5` counts G5 `pass` vs check `ambiguous` as agreement; neither the check nor the label sheet looks for citizenship or permanent-residence wording |
| 32 | Local copies are deleted 30 days after final grading | **U** (plan, not done) | [REGISTER.md](REGISTER.md) states the rule; no deletion log exists | Future tense only ([REGISTER-REVIEW.md G4](REGISTER-REVIEW.md#g4-retention-has-no-date-no-owner-and-no-tool-coverage-outside-out)) |
| 33 | The deferral case (7981587) records a stop-and-ask reason in the gate | S-scoped | Post-freeze extra case, 2026-12-09, synthetic-test, build `e1b5834d`: [evidence/register-deferral/RESULT.md](evidence/register-deferral/RESULT.md). It recorded `sponsorship_ambiguous` (escalate) with the quote at offset 3526. The machine decision was refuse because G1 and G3 failed. Nothing was written | Blocked upstream: the escalation was not isolated. The case is outside the frozen manifest and the 24-case rate. Isolated stop-and-ask is shown by C11/C12 (`location_conflict`, escalate; rows 2, 42) and, on a real posting, by 7292520 (row 38) |

```mermaid
graph LR
  subgraph Records
    R1[evaluation/results.json]
    R2[evidence/controlled-failure/]
    R3[evidence/recovery/]
    R4[evidence/live-run/]
    R5[APPROVAL.md ee1a32ae]
    R6[test-runs/js5-recovery-suite.txt]
    R7[evidence/post-review/]
    R8[test-runs/js5-post-review-suite.txt]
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
  C35[8243617 fooled the gate] --> R7
  C37[day-2 skip 941/955] --> R7
  C40[12 new path tests] --> R8
  C42[fresh rerun 24/24] --> R7
  C24[every job is live]:::u
  C28[shortlist approved]:::u
  classDef u fill:#fff,stroke:#000,stroke-dasharray:4 3
```

Dashed nodes are unsupported claims with no edge to a record. Evidence used by many claims: `evaluation/results.json` supports rows 1–5, and `evidence/recovery/` supports rows 13–19. A defect in either harness would weaken all of those rows. Both were written by Claude Code, so they are the records most worth a second check.

## Claims removed by Tushar's decision (2026-12-09)

- **The combined target-block figure** (first attempt plus the C21 rerun) is removed everywhere. Report **15/16 as scored** (row 3) and the **C21 scorer rerun** separately (row 16). The post-run note in `evaluation/RESULTS.md` was edited to match, with a dated note. Earlier commit messages cannot be changed.
- **The JS3 background rejection count** is removed. Its only source, `../js3-filter-tool-score/out/filter-v0.2/summary.json`, is untracked, and the count mixed `reject` with `cannot_tell`. APPROVAL.md §5 still mentions the figure, as a rule not to report it as this gate's skip rate. That frozen rule file was not edited.

## Post-freeze runs, after review REVIEW-2026-12-09 (2026-12-09)

All in synthetic-test mode, build `e1b5834d…` before and after, no code change ([evidence/post-review/RESULTS.md](evidence/post-review/RESULTS.md)).

| # | Claim | Status | Evidence | Residual gap |
|---|---|---|---|---|
| 35 | **The gate was fooled by a keyword-only posting:** 8243617 (Machine Learning Engineer, Radar) got machine decision `allow` with no reasons | S | [f01-keyword-only/propose-8243617.txt](evidence/post-review/f01-keyword-only/propose-8243617.txt); packet `post-review-f01-8243617-r1.json` | Same posting the frozen manifest scored as a correct allow (C02); that score is unchanged |
| 36 | 8089353 was refused, but only because the frozen filter score (1) fell below its threshold (2) | S | [f01-keyword-only/propose-8089353.txt](evidence/post-review/f01-keyword-only/propose-8089353.txt) | The gate has no check that recognizes a keyword-only match |
| 37 | Of the 955 `live` postings in day-2 memory v3: 14 allow, 935 refuse, 5 defer, 1 escalate; skip rate 941/955 (98.5%) | S-scoped | [f10-day2-sweep/results.json](evidence/post-review/f10-day2-sweep/results.json), [decisions.jsonl](evidence/post-review/f10-day2-sweep/decisions.jsonl) | Machine decision only, one posting per proposal; evidence dated 2026-12-04 |
| 38 | 940 of the 941 skips carry a frozen JS3 filter reason; only 7292520 (`location_conflict`, escalate) was skipped by the gate's own checks alone | S | `decisions.jsonl` (reason codes per posting) | The skip rate mostly measures the JS3 filter, not the JS5 gate |
| 39 | All 14 allows, including the five live picks, are sponsorship-silent | S | `results.json` → `allow_sponsorship` {unknown/silent: 14} | Silence is not availability |
| 40 | `packet_tampered`, `approval_mismatch`, `url_out_of_scope` and expiry on the execute path now have tests, and all 12 pass | S | [tests/test_claude_post_review.py](tests/test_claude_post_review.py); [js5-post-review-suite.txt](evidence/test-runs/js5-post-review-suite.txt) | Written by Claude Code after the review. Phone-number output check and live-clock expiry still untested |
| 41 | The full suite passes: 97 tests at build `e1b5834d…` | S | [js5-post-review-suite.txt](evidence/test-runs/js5-post-review-suite.txt) | Claude Code wrote every test |
| 42 | Rerun of all 24 controlled cases in a fresh workspace with fresh IDs: 24 executed, 0 errors, 8/9/5/2, 16/16 correct target blocks | S-scoped | [f11-rerun-24/results.json](evidence/post-review/f11-rerun-24/results.json) | **Amended scorer.** C21's change (wrong reason → correct) is the scorer's, not the gate's; the first attempt stays 15/16 as scored. An earlier attempt of the script lacked `labels/` and is kept |
| 43 | The gate's skip rate on real postings is at least half | S-scoped | Row 37 | True of the whole live snapshot, but nearly all of it is the JS3 filter (row 38). The live proposal itself was hand-picked and skipped 0/5 |

## Output content (added 2026-12-11)

| # | Claim | Status | Evidence | Residual gap |
|---|---|---|---|---|
| 44 | The saved output makes no pay or remote-work claim | S-scoped | `agent/gate/proposal.py` `claims_check` docstring (the output has only fixed keys copied from the evidence; locations are labeled "as listed"); [BUILD-NOTES.md](BUILD-NOTES.md#choices-where-the-contracts-are-silent) item 19 ("Pay is never included"); the live packet's `output_text` has no pay wording, and "Remote" appears only inside the employer's own string in `locations_as_listed` (6042172: "US-Remote, Chicago, Seattle, San Francisco"; checked by Claude Code on 2026-12-11) | By construction only. No dedicated test checks `output_text` for pay or remote-work wording |

Row numbers 6 and 34 are left unused so the other row references stay valid.

## Orphan claims removed

**Removed: "The recon flagged 10 tracked JS2 evidence files and one JS3 `out/` summary."** ([REGISTER.md](REGISTER.md), "Data", paragraph after the table.)

- **Why it is an orphan.** No recon record exists in the repository: `grep -ri recon` in JS5 matches only REGISTER.md. No file or commit records a count of 10. The reproducible count is 14 JS2 files. The same paragraph already says so, and `git grep` on 2026-12-09 confirms it.
- **What replaces it in the final report:** "A literal search of tracked files on 2026-12-09 found the home-folder prefix in 14 JS2, 6 JS3 and 8 JS4 files, and 0 JS5 files." That sentence traces to a command anyone can rerun. *(Corrected 2026-12-09 after review F06: an earlier version of this line said REGISTER.md was unchanged. In fact the replacement proposed in [REGISTER-REVIEW.md G3](REGISTER-REVIEW.md#g3-tracked-files-with-a-home-path-that-the-register-does-not-list) was applied to REGISTER.md in `5259c166`, and the sentence above was deleted from it there.)*

**Removed (second orphan, after review F06): "The recon found no previous retention or deletion rule for these artifacts."** ([REGISTER.md](REGISTER.md), "Data", first paragraph.) It cites the same "recon", for which no record exists. It was deleted from REGISTER.md on 2026-12-09 and replaced by a claim the record supports: "No deletion has been run yet" (no `out/deletion-log.jsonl` exists).

**Second orphan noted (not used in the report):** RECOVERY.md's post-run note says `controlled_failure()` printed "prediction WRONG" to the console. The note itself says that line "is not saved anywhere". Do not cite it as evidence of anything.
