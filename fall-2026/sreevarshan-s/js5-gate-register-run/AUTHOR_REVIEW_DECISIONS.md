# AUTHOR_REVIEW_DECISIONS.md: findings R1–R16, proposed dispositions and the author's classifications

*Prepared by Claude (Claude Code) on 2026-12-13 for the author.*

- Every **proposed disposition** below is Claude's recommendation, based on the evidence cited next to it. Claude wrote them on 2026-12-13, before the author replied.
- The original review record is in [packet/audit-note.md](packet/audit-note.md) and is kept unchanged.

## The author's classifications (recorded 2026-12-13)

On 2026-12-13 the author stated that they had reviewed the summaries of findings R1–R16 and agreed with the recommended classifications.

| Classification | Findings | Total |
|---|---|---|
| GENUINE | R1, R2, R3, R4, R6, R8, R9, R10, R11, R12, R13, R15, R16 | 13 |
| PARTIALLY GENUINE | R5, R7, R14 | 3 |
| FALSE POSITIVE | none | 0 |

**Scope of the author's review.** As the author put it (condensed):

- They considered and accepted the findings on the basis of the summaries and the supporting reports presented to them.
- They did **not** personally inspect every code change, independently reproduce every defect, or write the regression tests. Claude Code wrote the tests.

**The classification is separate from the technical status.**

- A GENUINE finding may be fixed (for example R3–R8), mitigated by failing closed (R1), or still a documented limitation (R10, R16).
- The status column is Claude's technical record. The classification is the author's.

The author made this decision on 2026-12-13. No earlier record in this repository contains it.

**Who did the review.** Claude and a Claude subagent reviewed code that Claude wrote, on 2026-12-07 ([audit note](packet/audit-note.md#critical-review-findings-recorded-before-any-fix)). This is not an independent human review.

**Proposed dispositions.**
- GENUINE: 12 findings.
- PARTIALLY GENUINE: 3 findings (R5, R7, R14).
- FALSE POSITIVE: none.
- INCONCLUSIVE: none, but R8 was found by reading the code, not by running it.

The absence of a false positive was a judgment for the author to check; the author confirmed it on 2026-12-13. A reviewer that shares the author's blind spots tends to find real but narrow problems.

## Quick table

| id | finding (short) | reproduced | fixed / current status | proposed | author decision |
|---|---|---|---|---|---|
| R1 | A forged production approval record was accepted | yes (reviewer and Claude) | fail closed: rule 16 refuses every production record (C22) | GENUINE | **GENUINE**, confirmed by the author 2026-12-13 |
| R2 | The forgery test was a strawman | yes | realistic forgery N22e added | GENUINE | **GENUINE**, confirmed by the author 2026-12-13 |
| R3 | The refresh path was always rechecked against stale evidence | yes | fixed (C16) | GENUINE | **GENUINE**, confirmed by the author 2026-12-13 |
| R4 | A crash between write and audit allowed a replay | yes (reviewer) | fixed (C18) | GENUINE | **GENUINE**, confirmed by the author 2026-12-13 |
| R5 | A torn audit line was fatal | yes (reviewer) | fixed (C19) | PARTIALLY GENUINE | **PARTIALLY GENUINE**, confirmed by the author 2026-12-13 |
| R6 | PAUSE could be bypassed with `--root` | yes (reviewer) | fixed (C20) | GENUINE | **GENUINE**, confirmed by the author 2026-12-13 |
| R7 | The two fingerprint implementations disagreed on edge inputs | yes (reviewer) | fixed for the listed inputs | PARTIALLY GENUINE | **PARTIALLY GENUINE**, confirmed by the author 2026-12-13 |
| R8 | The stored fingerprint was unchecked and used as a path | no (found by reading the code) | fixed (C17) | GENUINE | **GENUINE**, confirmed by the author 2026-12-13 |
| R9 | Negated or ambiguous requirement text was a hard skip | yes (reviewer) | fixed (C23, C25 after D5) | GENUINE | **GENUINE**, confirmed by the author 2026-12-13 |
| R10 | Greenhouse descriptions were never screened | yes | uncertainty preserved (C24); the limitation remains | GENUINE | **GENUINE**, confirmed by the author 2026-12-13 |
| R11 | Stale documentation | yes | fixed | GENUINE | **GENUINE**, confirmed by the author 2026-12-13 |
| R12 | Link checking was incomplete | yes | fixed | GENUINE | **GENUINE**, confirmed by the author 2026-12-13 |
| R13 | Register descriptions were inaccurate | yes | fixed | GENUINE | **GENUINE**, confirmed by the author 2026-12-13 |
| R14 | An injected clock was accepted in production | yes (reviewer) | fixed (C21) | PARTIALLY GENUINE | **PARTIALLY GENUINE**, confirmed by the author 2026-12-13 |
| R15 | Upstream attribution was stated as if verified | yes | fixed | GENUINE | **GENUINE**, confirmed by the author 2026-12-13 |
| R16 | Test runs wrote 4 lines to the production audit log | yes (file read) | contained: not repeatable since the R6/R14 fixes; lines kept and documented | GENUINE | **GENUINE**, confirmed by the author 2026-12-13 |

**Commits referred to below.**

| commit | what it holds |
|---|---|
| 0e87c4f | review-fix tests committed first (17 of 18 failing) |
| 32c4833 | fixes for R2–R8 and R11–R15 |
| 71af384 | NARROW tests committed first (35 of 37 failing) |
| cdb8c2f | NARROW fixes for R1, R9 and R10 |
| 86cb7f1 | D5 tests committed first (12 failing) |
| 1eab2b4 | D5 fix |

The counts of tests failing before each fix are as recorded in the commit messages and [TEST_RESULTS.md](TEST_RESULTS.md).

## Details

### R1: forged approval record

- **Original finding.** A hand-written `approvals/<fp>.json` was accepted in production. It carried the author's name, `recorded_by: "js5.approve (tty)"` and `fixture: false`. The TTY was checked only by the CLI, and a record's fields are plain strings.
- **Evidence.** `js5/approval.py`, rules 4–6 (before the fix). Reproduced by the reviewer and by Claude: the record was approved and 2 entries were written.
- **Tests.**
  - `tests/test_narrow_r1_r9_r10.py::test_fabricated_production_record_fails_only_rule_16`
  - `tests/test_narrow_r1_r9_r10.py::test_even_a_cli_recorded_production_record_does_not_authorize`
  - `tests/test_offline_run_and_demo.py::test_fabricated_production_record_demo_is_refused_and_keeps_no_record`
  - evaluation case N22e
- **What changed.** Rule 16 (C22, APPROVAL.md v0.6) refuses every production record, including one written by `js5.approve`. The demonstration in `output/demo/fabricated_production_record_refused/` shows the refusal `[16]` with nothing written.
- **Current status.** Fail closed. The author kept it in decision D5.1.
- **Remaining limitation.** This is a refusal, not authentication. No real approval path exists, and lifting rule 16 needs an authorship mechanism the agent cannot forge, such as a key it cannot reach or signed commits.
- **Proposed: GENUINE.** It was reproduced end to end, and it let any process that can write a file create an "approval".
- **Author decision (2026-12-13):** **GENUINE**. The author confirmed the proposed classification, on the basis of the summaries and supporting reports. The technical status above is a separate matter.

### R2: weak forgery test

- **Original finding.** Mechanism case N22c used a wrong `recorded_by`, so it was refused for a trivial reason and did not test forgery.
- **Evidence.** `js5/evaluate.py`, case N22c (before the fix).
- **Tests.** `tests/test_evaluate.py` (10 mechanism cases); N22e in `eval/cases.json`.
- **What changed.** N22c was relabelled as a mislabelled record, and N22e was added as a realistic forgery. N22e is now expected to be refused with `[16]`.
- **Current status.** Fixed.
- **Remaining limitation.** N22e is one forgery shape and does not cover every form a forged record could take.
- **Proposed: GENUINE.** The test that was cited for the forgery claim did not exercise forgery.
- **Author decision (2026-12-13):** **GENUINE**. The author confirmed the proposed classification, on the basis of the summaries and supporting reports. The technical status above is a separate matter.

### R3: the refresh path checked stale evidence

- **Original finding.** Rule 8 always re-checked against the bundled `inputs/js4/liveness_results.json`, even when the proposal was built from a refreshed file.
- **Evidence.** `js5/approval.py`, rule 8. Reproduced: `defer stale_evidence` at the recheck.
- **Test.** `tests/test_review_fixes.py::test_rule8_rechecks_against_the_proposals_liveness_file`
- **What changed.** Rule 8 now uses the liveness file named in the proposal's `source_snapshot` (C16).
- **Current status.** Fixed.
- **Remaining limitation.** It has been shown only with a synthetic refreshed file. No live refresh has ever run (G2).
- **Proposed: GENUINE.** The documented path (refresh, rerun, approve) could never authorize anything.
- **Author decision (2026-12-13):** **GENUINE**. The author confirmed the proposed classification, on the basis of the summaries and supporting reports. The technical status above is a separate matter.

### R4: crash and replay

- **Original finding.** The shortlist was written before the `executed` audit line. A crash between the two allowed a replay, so the shortlist went from 2 to 4 to 6 entries.
- **Evidence.** `js5/supervised_run.py` (before the fix); reproduced by the reviewer.
- **Tests.**
  - `tests/test_review_fixes.py::test_crash_after_shortlist_write_does_not_allow_replay`
  - `tests/test_review_fixes.py::test_shortlist_entries_count_as_executed_even_if_audit_is_lost`
- **What changed.** An `executing` intent line is written and fsynced before the write, and shortlist entries count as executions (C18).
- **Current status.** Fixed.
- **Remaining limitation.** A crash between the intent line and the write leaves an approval that was refused and never executed. Recovering needs a new proposal.
- **Proposed: GENUINE.** The replay was reproduced, and it breaks the "act once" promise.
- **Author decision (2026-12-13):** **GENUINE**. The author confirmed the proposed classification, on the basis of the summaries and supporting reports. The technical status above is a separate matter.

### R5: torn audit record

- **Original finding.** A torn last audit line made every later run raise an error, with no audit record.
- **Evidence.** `read_audit` (before the fix); reproduced by the reviewer.
- **Test.** `tests/test_review_fixes.py::test_torn_audit_line_is_tolerated_and_reported`
- **What changed.** Torn lines are counted in `torn_audit_lines` instead of being fatal (C19).
- **Current status.** Fixed.
- **Remaining limitation.** None known.
- **Proposed: PARTIALLY GENUINE.** The behaviour was real, but it failed closed and was never unsafe. The problem was recovery and availability, not a safety hole.
- **Author decision (2026-12-13):** **PARTIALLY GENUINE**. The author confirmed the proposed classification, on the basis of the summaries and supporting reports. The technical status above is a separate matter.

### R6: PAUSE bypass

- **Original finding.** PAUSE was read from `--root`, and production accepted `--root`, which also chose which `scorer.py` is executed.
- **Evidence.** `js5/supervised_run.py` (before the fix); reproduced by the reviewer.
- **Tests.**
  - `tests/test_review_fixes.py::test_pause_in_repository_root_applies_whatever_root`
  - `tests/test_review_fixes.py::test_production_cli_refuses_root`
- **What changed.** The repository's `PAUSE` always applies, and production refuses `--root` (C20).
- **Current status.** Fixed.
- **Remaining limitation.** PAUSE stops the supervised run only. It does not stop someone from editing files by hand.
- **Proposed: GENUINE.** It bypassed a stated stop control.
- **Author decision (2026-12-13):** **GENUINE**. The author confirmed the proposed classification, on the basis of the summaries and supporting reports. The technical status above is a separate matter.

### R7: fingerprint implementations disagreed

- **Original finding.** `js5/canonical.py` and `js5/check_fingerprint.py` disagreed on edge inputs:
  - trailing newlines in ids;
  - non-ASCII digits in times;
  - `schema_version: true`;
  - a top-level `recommendation`;
  - NFC-duplicate approvers;
  - non-string fields.
- **Evidence.** The reviewer's differential script.
- **Test.** `tests/test_review_fixes.py::test_both_implementations_refuse_edge_inputs` (8 cases).
- **What changed.** Both implementations now use full-match ASCII patterns, reject booleans, and apply the same type and NFC checks.
- **Current status.** Fixed for the listed inputs.
- **Remaining limitation.** The case list is not exhaustive.
- **Proposed: PARTIALLY GENUINE.** The disagreement was real, so "two agreeing implementations" was overstated. However, no collision and no unhashed meaningful change was found.
- **Author decision (2026-12-13):** **PARTIALLY GENUINE**. The author confirmed the proposed classification, on the basis of the summaries and supporting reports. The technical status above is a separate matter.

### R8: unverified stored fingerprint

- **Original finding.** A stored `fingerprint` was never required to equal the recomputed one. It was used unchecked in a file path and written into shortlist entries.
- **Evidence.** `js5/supervised_run.py` and `js5/approval.py` (before the fix). Found by reading the code; not reproduced at runtime.
- **Tests.**
  - `tests/test_review_fixes.py::test_stored_fingerprint_must_equal_recomputed`
  - `tests/test_review_fixes.py::test_non_hex_stored_fingerprint_is_not_used_as_a_path`
- **What changed.** Rule 1 requires the stored value to equal the recomputed one. A path is used only for 64 hex characters, and entries carry the recomputed value (C17).
- **Current status.** Fixed.
- **Remaining limitation.** The path-traversal risk was inferred from the code, not demonstrated.
- **Proposed: GENUINE.** The missing check is visible in the old code, and the regression tests pin the behaviour. The author may prefer INCONCLUSIVE because no exploit was run.
- **Author decision (2026-12-13):** **GENUINE**. The author confirmed the proposed classification, on the basis of the summaries and supporting reports. The technical status above is a separate matter.

### R9: negation and ambiguity

- **Original finding.** Text and title patterns had no negation handling. For example, "No security clearance required" became a clearance skip, and "Associate Product Manager" was skipped.
- **Evidence.** `js5/gate.py` patterns (before the fix); reproduced by the reviewer.
- **Tests.**
  - `tests/test_narrow_r1_r9_r10.py::test_clearance_classification`
  - `tests/test_narrow_r1_r9_r10.py::test_sponsorship_classification`
  - `tests/test_r9_work_authorization.py` (23 items)
- **What changed.**
  - C23 handles negation and hedges at the clause level.
  - C25 makes generic work-authorization wording a hedge, so it gets the `sponsorship_unverified` flag (the author's policy D5.2).
  - Explicitly incompatible wording is still a skip.
- **Current status.** Fixed. None of the 47 real outcomes changed.
- **Remaining limitation.** The patterns are Claude's heuristics and are not exhaustive.
- **Proposed: GENUINE.** The false skips were reproduced on realistic wording, even though none occurred in the real data.
- **Author decision (2026-12-13):** **GENUINE**. The author confirmed the proposed classification, on the basis of the summaries and supporting reports. The technical status above is a separate matter.

### R10: missing Greenhouse description screening

- **Original finding.** The Greenhouse postings have no description text, so E7 and E8 never screened them. These are the only postings that have ever been proposed.
- **Evidence.** `js5/evidence.py`; the JS2 snapshot has no Greenhouse descriptions.
- **Tests.**
  - `tests/test_narrow_r1_r9_r10.py::test_real_greenhouse_records_have_no_text_and_say_so`
  - `tests/test_narrow_r1_r9_r10.py::test_greenhouse_without_text_is_never_treated_as_eligible`
- **What changed.** Records say `text_screen: unavailable…`, and both `*_unverified` flags are always set (C24).
- **Current status.** The uncertainty is preserved, not resolved. The author decided against further Greenhouse requests now (D5.3).
- **Remaining limitation.** Sponsorship and clearance requirements for the 33 Greenhouse postings are unknown.
- **Proposed: GENUINE.** The specification read as if every posting's text was screened.
- **Author decision (2026-12-13):** **GENUINE**. The author confirmed the proposed classification, on the basis of the summaries and supporting reports. The technical status above is a separate matter.

### R11: stale documentation

- **Original finding.** Several statements were stale:
  - ARCHITECTURE.md said "no gate code" and "not triggered";
  - TEST_RESULTS.md said 76 tests;
  - README.md had old counts;
  - the APPROVAL.md header was out of date.
- **Evidence.** File reads.
- **Test.** `tests/test_check_links.py::test_repository_links_all_resolve`
- **What changed.**
  - ARCHITECTURE.md was marked historical.
  - The counts and headers were corrected.
  - On 2026-12-13, current-status notes for v0.7 were added (commit a7788e2).
- **Current status.** Fixed.
- **Remaining limitation.** The documents are long, so later drift is possible.
- **Proposed: GENUINE.** The statements were false against the files.
- **Author decision (2026-12-13):** **GENUINE**. The author confirmed the proposed classification, on the basis of the summaries and supporting reports. The technical status above is a separate matter.

### R12: incomplete link checking

- **Original finding.** Some references pointed to things that did not exist (`js5.run_gate`, planned test files, documents not yet written). The checker ignored backticked paths.
- **Evidence.** grep and ls.
- **Tests.** `tests/test_check_links.py` (5 tests).
- **What changed.** `js5/check_links.py` now checks backticked repository paths and test references written as a test file path followed by `::` and a test name.
- **Current status.** Fixed: 0 broken links.
- **Remaining limitation.** ARCHITECTURE.md is exempt as historical, and external URLs are not fetched.
- **Proposed: GENUINE.**
- **Author decision (2026-12-13):** **GENUINE**. The author confirmed the proposed classification, on the basis of the summaries and supporting reports. The technical status above is a separate matter.

### R13: inaccurate register descriptions

- **Original finding.** REGISTER.md said `output/refresh/**` held "status codes only", but it holds ids, titles, URLs and details. Not every module that writes files was listed.
- **Evidence.** `js5/refresh_liveness.py`.
- **Tests.**
  - `tests/test_register.py::test_every_stored_data_file_has_a_register_row`
  - `tests/test_register.py::test_only_listed_modules_write_files`
- **What changed.** The rows were corrected.
- **Current status.** Fixed.
- **Remaining limitation.** The register as a whole is pending the author's review.
- **Proposed: GENUINE.**
- **Author decision (2026-12-13):** **GENUINE**. The author confirmed the proposed classification, on the basis of the summaries and supporting reports. The technical status above is a separate matter.

### R14: injected production clock

- **Original finding.** `supervised_run.run(now=...)` accepted any time in production mode. Only the CLIs enforced the real clock.
- **Evidence.** The reviewer's script.
- **Test.** `tests/test_review_fixes.py::test_injected_clock_refused_for_production_folders`
- **What changed.** An injected clock is refused with the production folders, in the API as well as the CLI (C21).
- **Current status.** Fixed.
- **Remaining limitation.** It trusts the system clock.
- **Proposed: PARTIALLY GENUINE.** The documented entry points (the CLIs) already used the real clock. The gap was only in direct API use, which the agent's own code did not do in production.
- **Author decision (2026-12-13):** **PARTIALLY GENUINE**. The author confirmed the proposed classification, on the basis of the summaries and supporting reports. The technical status above is a separate matter.

### R15: upstream attribution

- **Original finding.** "Labels reviewed by the author 2026-11-24" and "weights hand-set by the author" repeated JS3's records as if JS5 had verified them.
- **Evidence.** The APPROVAL.md and REGISTER.md wording.
- **Test.** None (wording); checked by file reads.
- **What changed.** The wording now reads "as recorded by JS3, not verified in JS5".
- **Current status.** Fixed.
- **Remaining limitation.** The JS3 labels themselves remain unverified in JS5.
- **Proposed: GENUINE.** The attribution of human review was borrowed, not observed.
- **Author decision (2026-12-13):** **GENUINE**. The author confirmed the proposed classification, on the basis of the summaries and supporting reports. The technical status above is a separate matter.

### R16: test residue in the production audit log (found 2026-12-13)

- **Original finding.** `output/audit.jsonl` has 8 lines. Lines 2–5 were written by test runs on 2026-12-07, before the R6 and R14 fixes. Two of them carry the injected clock `2026-12-01T13:00:00Z`.
- **Evidence.** `output/audit.jsonl`, committed in 32c4833; details in [packet/audit-note.md](packet/audit-note.md#finding-r16-found-2026-12-13).
- **Tests.** `tests/test_review_fixes.py::test_production_cli_refuses_root` and `tests/test_review_fixes.py::test_injected_clock_refused_for_production_folders` close the paths that wrote the lines.
- **What changed.** Nothing was deleted, because the log is append-only. The lines are documented in REGISTER.md and in `packet/evidence.md`.
- **Current status.** Contained. A full test run leaves the file unchanged.
- **Remaining limitation.** The production log still holds 4 lines that are not real runs.
- **Proposed: GENUINE.** It damages the integrity of the audit log.
- **Author decision (2026-12-13):** **GENUINE**. The author confirmed the proposed classification, on the basis of the summaries and supporting reports.
