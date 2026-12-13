# Audit note

*Claude's draft, 2026-12-07; PENDING the author's review. Every finding below waits on the author's judgment. Claude reviewed its own work here, so this is not an independent audit.*

*Current-status note (2026-12-13): the author confirmed the classifications on 2026-12-13: 13 GENUINE (R1–R4, R6, R8–R13, R15, R16), 3 PARTIALLY GENUINE (R5, R7, R14) and 0 FALSE POSITIVE. They based this on the summaries and supporting reports, and did not personally inspect every code change, reproduce every defect or write the tests ([../AUTHOR_REVIEW_DECISIONS.md](../AUTHOR_REVIEW_DECISIONS.md)). The text below is kept as written.*

## Expected weaknesses (recorded before the review)

These were written before the critical review in the next section was run.

1. **Single-author expected outcomes.** Claude wrote the evaluation predictions, the cases and the code. A 22/22 match shows the code and the expectations agree, not that either is right (PM6 in [premortem.md](premortem.md)).
2. **Greenhouse text is missing.** E7 and E8 cannot see Greenhouse descriptions, so the sponsorship and clearance checks are weak for 33 of the 47 postings.
3. **Stale evidence.** The only real run deferred everything. The valid path has been shown only in SEEDED test mode ([evidence](evidence.md#seeded-and-synthetic-demonstrations)).
4. **The TTY check is a guard, not proof of a human.** A person or program with a real terminal could run `js5.approve` ([gates](gates.md#human-gates)).
5. **Chapter text unavailable.** The Chapter 14/15 text was not on disk. The register and the packet follow the author's list of requirements, not the chapter itself.
6. **Spec status drift.** APPROVAL.md v0.3 and v0.4 are PENDING review, but the code implements them.
7. **Fingerprint coverage.** `recommendation` and fields starting with `_` are not hashed (by design). A changed recommendation text is not detected.
8. **Header text may be out of date.** Some status lines written early (for example "No proposal exists yet" in APPROVAL.md) may no longer be accurate.

## Critical review (findings recorded before any fix)

**How the review was done.** A Claude subagent was given the code and the documents, but not this note. It ran read-only, worked only in scratch copies, and made no network request, on 2026-12-07 between about 21:10Z and 21:25Z. Claude reproduced R1 and R3 independently (`/private/tmp/...` scratch script, not kept in the repository). This is **not a human or independent audit**, and every finding is **pending the author's judgment**. The "fixed" column is filled in after this commit (see [Fix status](#fix-status)).

| id | area | finding | evidence | why it matters | remediation proposed | reproduced |
|---|---|---|---|---|---|---|
| R1 | false approvals, consent | A hand-written `approvals/<fp>.json` with the author's name, `recorded_by: "js5.approve (tty)"` and `fixture: false` is accepted in production. The TTY is checked only by the CLI; the record's fields are plain strings | `js5/approval.py` rules 4–6; reproduced by the reviewer and by Claude: `approve`, 2 entries written | Any process that can write a file, the agent included, can produce a "real" approval. REGISTER.md and the evidence graph overstated the guard | No code fix in scope can tell a human's file from a forged one. Bind records to something the agent cannot produce (a key or signed commit held by the author); until then, state the trust assumption and withdraw the overstated claims | yes |
| R2 | unsupported claims | The "forged production record" mechanism case N22c used a wrong `recorded_by`, so it was refused trivially | `js5/evaluate.py` N22c | The test backing the forgery claim was a strawman | Add a realistic forgery case that records the gap | yes |
| R3 | false skip of the real path | Rule 8 always re-checked against the bundled `inputs/js4/liveness_results.json`, even when the proposal was built from a refreshed liveness file | `js5/approval.py` rule 8; reproduced: `defer stale_evidence` at the recheck | The documented path (refresh, rerun, approve, run) could never authorize anything | Recheck against the liveness file named in the proposal's `source_snapshot` | yes |
| R4 | failure recovery | The shortlist was written before the `executed` audit line; a crash in between allowed a replay (2 → 4 → 6 entries) | `js5/supervised_run.py` | Rule 14 relied only on the audit log | Write an intent line first, and treat shortlist entries with the same fingerprint as executed | yes (reviewer) |
| R5 | failure recovery | A torn last audit line made every later run raise, with no audit record | `read_audit` | Fails closed, but cannot recover without editing an append-only file | Tolerate and report torn lines | yes (reviewer) |
| R6 | safety boundary | PAUSE was read from `--root`, and production accepted `--root`, which also chose which `scorer.py` is executed | `js5/supervised_run.py` | The PAUSE promise could be bypassed, and code could be run from any folder | Check PAUSE in the repository; refuse `--root` outside test mode | yes (reviewer) |
| R7 | fingerprint validity | `canonical.py` and `check_fingerprint.py` disagree on edge inputs: trailing newline in ids and hashes (`$`), non-ASCII digits in times, `schema_version: true`, top-level `recommendation`, NFC duplicate approvers, non-string `spec_version`/`candidate_ref` | reviewer's differential script | "Two agreeing implementations" was not fully true. No collision and no unhashed semantic change was found | Fullmatch ASCII patterns, explicit bool rejection, identical type checks, differential tests | yes (reviewer) |
| R8 | fingerprint validity | The stored `fingerprint` was never required to equal the recomputed one; it was used unchecked in a file path, and written into shortlist entries | `js5/supervised_run.py`, `js5/approval.py` | Path traversal; entries could name a fingerprint that does not match their content | Require a 64-hex stored value equal to the recomputed one; write the recomputed value | no (code read) |
| R9 | false skips | Text and title patterns have no negation handling: "No security clearance required" → clearance skip; "Associate Product Manager", "Engineer, Staff Tools", "Intern Program Coordinator" → skipped | `js5/gate.py` patterns | Latent false skips. None occurred in the real data (no real skip came from a text rule) | Pattern changes are the author's call (D1, Q2); record them as counterexamples | yes (reviewer) |
| R10 | sponsorship uncertainty | Greenhouse postings have no text, so E7/E8 never screen the only postings ever proposed | `js5/evidence.py` | The spec reads as if posting text is screened | State it in APPROVAL.md and gates.md | yes |
| R11 | unsupported claims | Stale statements: ARCHITECTURE.md ("no gate code", "not triggered"), TEST_RESULTS.md (76 tests), README ("six non-skipped"; "two skips"), APPROVAL.md header ("No proposal has been built") | file reads | Documents false against the files | Update, or mark as historical | yes |
| R12 | missing links | References to absent things: `js5.run_gate`, ARCHITECTURE's planned test files, DECISION.md and SIGN_OFF.md (not yet written). `check_links` ignores backticked paths | grep, ls | Broken references that the validator cannot see | Fix the references; extend the validator to backticked repository paths | yes |
| R13 | governance | REGISTER says `output/refresh/**` holds "status codes only" (it holds ids, titles, URLs, details); the modules that write to the repository by default are not all listed | `js5/refresh_liveness.py` | Register inaccurate | Correct the rows | yes |
| R14 | expired evidence | The production real clock is enforced only by the CLIs; `supervised_run.run(now=...)` accepts any time in production mode | the reviewer's script | The guarantee depends on the wrapper | Refuse an injected clock in production against the production folders | yes (reviewer) |
| R15 | human attribution | "labels reviewed by the author 2026-11-24" and "weights hand-set by the author" repeat what JS3 recorded; this repository does not verify them | APPROVAL.md, REGISTER.md | Attribution borrowed from upstream records | Say "as recorded by JS3, not verified here" | yes |

**The reviewer also confirmed:**

- no network use outside `refresh_liveness.py`;
- the controlled-failure Part 1 is byte-identical between aa6a603 and HEAD, and the prediction commit precedes the trigger run;
- all `spec_sha256` values in `output/` match APPROVAL.md;
- no false claim that the author approved, reviewed or signed anything beyond v0.2 as the implementation spec.

## Fix status

Fixes were made by Claude on 2026-12-07/08. The regression tests (`tests/test_review_fixes.py`) were committed failing before the fixes. **The author has not reviewed any fix.** Every row is pending the author's judgment.

| id | fixed? | what changed | verified by | still unresolved |
|---|---|---|---|---|
| R1 | **fail closed since 2026-12-08** (see the [status table](#status-after-the-narrow-decision-2026-12-08)); before that: no. No code change can make the file system prove who wrote a file. Recorded as known gap N22e (expected `approve`, so the gap is visible in every evaluation); claims corrected (REGISTER, evidence graph C15) | `output/eval/mechanism_records.jsonl` N22e | **yes.** Options for the author: sign records with a key held outside the repository and the agent's reach; require the record to arrive in a git commit signed by the author; or accept the trust assumption explicitly |
| R2 | yes | N22c relabelled as a mislabelled record; N22e added as the realistic forgery | `tests/test_evaluate.py` (10 mechanism cases) | — |
| R3 | yes | Rule 8 re-checks against the liveness file the proposal names (APPROVAL.md C16) | `test_rule8_rechecks_against_the_proposals_liveness_file` | the refreshed path is shown only with a synthetic refreshed file; never with real fresh data |
| R4 | yes | `executing` intent line, fsynced before the write; shortlist entries count as executions (C18) | `test_crash_after_shortlist_write_does_not_allow_replay`, `test_shortlist_entries_count_as_executed_even_if_audit_is_lost` | a crash between the intent line and the write leaves a refused, never-executed approval; recovery is a new proposal |
| R5 | yes | torn lines counted in `torn_audit_lines` (C19) | `test_torn_audit_line_is_tolerated_and_reported` | — |
| R6 | yes | the repository `PAUSE` always applies; production refuses `--root` (C20) | `test_pause_in_repository_root_applies_whatever_root`, `test_production_cli_refuses_root` | — |
| R7 | yes | fullmatch ASCII patterns, bool rejection, identical type and NFC checks in both implementations | `test_both_implementations_refuse_edge_inputs` (8 cases) | the differential cases are the reviewer's list, not exhaustive |
| R8 | yes | rule 1 requires stored = recomputed; the stored value is used as a path only if it is 64 hex; shortlist entries carry the recomputed value (C17) | `test_stored_fingerprint_must_equal_recomputed`, `test_non_hex_stored_fingerprint_is_not_used_as_a_path` | — |
| R9 | **yes, since 2026-12-08** (see the [status table](#status-after-the-narrow-decision-2026-12-08)); before that: no, because the patterns are a policy decision (D1, Q2) | — | **yes, the author's decision**: add negation handling, or escalate instead of skipping on a text match |
| R10 | **yes, since 2026-12-08** (see the [status table](#status-after-the-narrow-decision-2026-12-08)); before that: documented only, in APPROVAL.md C9 and gates.md | — | **yes**: the Greenhouse text screen needs a fetch the author has not approved |
| R11 | yes | ARCHITECTURE.md marked historical; README counts corrected; APPROVAL.md header corrected; TEST_RESULTS.md rewritten (Phase J) | `js5.check_links` | — |
| R12 | yes | `js5.run_gate` reference removed; `check_links` now checks backticked repository paths and test references of the form tests/FILE.py::NAME; DECISION.md and SIGN_OFF.md written (Phase I) | `tests/test_check_links.py` | ARCHITECTURE.md (historical) is exempt from the backtick check |
| R13 | yes | REGISTER refresh row and write-permission row corrected | `tests/test_register.py` | — |
| R14 | yes | injected clocks are refused with the production folders, in the API as well as the CLI (C21) | `test_injected_clock_refused_for_production_folders` | — |
| R15 | yes | "as recorded by JS3, not verified in JS5" added in APPROVAL.md, REGISTER.md and the evaluation report | file reads | — |

**What the fixes changed elsewhere.**

- APPROVAL.md became v0.5. Its sha256 changed, so every fingerprint built after the change differs.
- `output/eval/` and `output/demo/` were regenerated, with the same outcomes.
- A second real offline run is in `output/runs/20261208T000046Z/`, with the same counts.
- `output/controlled_failure/` was **not** regenerated. It is the record of the trigger as run under v0.4 (spec sha256 `ac583ea7…`). `tests/test_controlled_failure.py` replays it under the current spec on every test run.

## Status after the NARROW decision (2026-12-08)

**The author's decision (their statement).** On 2026-12-08 the author said they had reviewed Claude's Phase A–J completion report and decided **NARROW**: fail closed on R1, fix R9, and preserve uncertainty for R10 (APPROVAL.md 13, D4). That is a decision about the report. It is **not** a record that the author reviewed the findings below, the code, or the tests. Claude applied the decision in commits 71af384 (tests, failing first) and cdb8c2f (fixes).

| id | finding | evidence | status | author's judgment still required? |
|---|---|---|---|---|
| R1 | Hand-written production record was accepted | N22e; `output/demo/fabricated_production_record_refused/trace.json`: refused by rule 16 alone, nothing written; `tests/test_narrow_r1_r9_r10.py` | **Fail closed** (C22). No production record authorizes, including one written by `js5.approve`. This is not human authentication: no authorship proof exists | **Yes.** Any real supervised run needs a verifiable authorship mechanism and a new decision to lift rule 16 |
| R2 | Forgery test was a strawman | N22e realistic forgery, now expected refused [16] | fixed | no, unless the author disagrees |
| R3 | Refreshed path could never pass rule 8 | `test_rule8_rechecks_against_the_proposals_liveness_file` | fixed (C16); synthetic file only | yes: the real path needs G2 (live refresh) |
| R4 | Crash between write and audit allowed replay | `test_crash_after_shortlist_write_does_not_allow_replay` | fixed (C18) | no |
| R5 | Torn audit line was fatal | `test_torn_audit_line_is_tolerated_and_reported` | fixed (C19) | no |
| R6 | PAUSE bypass via `--root` | `test_pause_in_repository_root_applies_whatever_root` | fixed (C20) | no |
| R7 | Fingerprint implementations disagreed on edge inputs | `test_both_implementations_refuse_edge_inputs` | fixed; the case list is not exhaustive | no |
| R8 | Stored fingerprint unchecked, used as a path | `test_stored_fingerprint_must_equal_recomputed` | fixed (C17) | no |
| R9 | Negated or hedged text was a hard skip | `test_clearance_classification` (13 cases), `test_sponsorship_classification` (12) | **fixed** (C23): negations removed, hedges give a flag. Patterns are Claude's and not exhaustive. `must be authorized to work` is still a skip (FN-1; superseded by D5, see the next table) | **Yes**: whether "must be authorized to work" should skip an F-1 OPT candidate (FN-1) |
| R10 | Greenhouse postings never text-screened | `test_real_greenhouse_records_have_no_text_and_say_so`; `text_screen: unavailable…` in records and proposals | **uncertainty preserved** (C24): both flags always set; not screened | **Yes**: whether to approve a description fetch (a new network scope) |
| R11 | Stale statements in documents | `js5.check_links`, file reads | fixed | no |
| R12 | Broken references the validator could not see | `tests/test_check_links.py` | fixed; ARCHITECTURE.md exempt as historical | no |
| R13 | Register rows inaccurate | `tests/test_register.py` | fixed | yes, the register as a whole is pending the author's review |
| R14 | Injected clock accepted in production | `test_injected_clock_refused_for_production_folders` | fixed (C21) | no |
| R15 | Attribution borrowed from JS3 records | APPROVAL.md, REGISTER.md wording | fixed | no |

"No" in the last column means Claude knows of nothing the author must decide. Every finding and fix is still Claude's work, and none has been independently reviewed.

## After the author's policy decisions (D5, 2026-12-08)

This updates the table above, which is kept as written.

| id | change | author's judgment still required? |
|---|---|---|
| R1 | The author decided rule 16 stays enabled until human-authenticity verification exists | No further decision now; a future one only if such a mechanism is built |
| R9 | The author decided generic work-authorization wording is not evidence of ineligibility. Applied as C25 (`tests/test_r9_work_authorization.py`, 23 test items); explicitly incompatible wording still skips | No; the pattern lists remain Claude's heuristics |
| R10 | The author decided no further Greenhouse requests now; kept as a documented limitation | No, as long as the limitation is accepted |

## Proposed author judgments (2026-12-13)

[../AUTHOR_REVIEW_DECISIONS.md](../AUTHOR_REVIEW_DECISIONS.md) gives Claude's proposed disposition for each of R1–R15, with its evidence and tests:

- 12 GENUINE;
- 3 PARTIALLY GENUINE (R5, R7, R14);
- no FALSE POSITIVE.

**Every author-decision field reads PENDING AUTHOR CONFIRMATION.** Nothing in this note says the author judged a finding. *(Written before the author replied. Update, 2026-12-13: the author confirmed the classifications on 2026-12-13: 13 GENUINE (R1–R4, R6, R8–R13, R15, R16), 3 PARTIALLY GENUINE (R5, R7, R14) and 0 FALSE POSITIVE. They based this on the summaries and supporting reports, and did not personally inspect every code change, reproduce every defect or write the tests.)*

The controlled failure has its own technical review, [../CONTROLLED_FAILURE_REVIEW.md](../CONTROLLED_FAILURE_REVIEW.md) (AUTHOR REVIEW: PENDING). The author's general decisions do not include a specific review of the recovery. *(Update, later on 2026-12-13: the author reviewed the recovery summary and judged the TEST-only recovery technically appropriate, acknowledging its limitations. The review is based on the recovery summary, the evidence it states and its limitations. The author did not personally replay the controlled failure, independently recompute the fingerprints, or inspect every underlying execution record. See the review section in that file.)*

**Independence.**
- Claude reviewed code Claude wrote, with a Claude subagent. Both share the same model and the same blind spots, so this is not independent human validation.
- The "independent" checkers are independent implementations: `js5/check_fingerprint.py` and `js5/check_skip_report.py` import nothing from `js5`. They are not independent people.
- The author ran the test suite on 2026-12-08 (their statement). Running tests is not a review of them.

## Finding R16 (found 2026-12-13)

A second read-only Claude subagent pass on 2026-12-13 found this. It is recorded after the fact, and **not** before any fix.

| id | finding | evidence | why it matters | status |
|---|---|---|---|---|
| R16 | Test runs wrote 4 lines to the production audit log | `output/audit.jsonl` lines 2–5, committed in 32c4833. Two lines have proposal `x.json`, written at 23:56:26Z and 23:56:41Z on 2026-12-07. That input is used by `tests/test_review_fixes.py::test_production_cli_refuses_root`, which was committed failing before the R6 fix, and by `tests/test_supervised_run.py`. Two lines have pytest temporary paths (`…/test_injected_clock_refused_fo0/proposal.json`) and the injected clock `2026-12-01T13:00:00Z` | The log is meant to hold only real production-mode runs. The injected-clock lines are the R14 gap itself, written to the real log | **Not repeatable now; lines kept.** The R14 fix refuses injected clocks with the production folders. After every full test run since, `git status` has shown no change to `output/audit.jsonl`, including on 2026-12-13. The lines were not deleted, because the log is append-only. They are documented in REGISTER.md and [evidence.md](evidence.md#real-observations). The author decides whether to keep them (REGISTER.md Section 6) |

Proposed disposition: **GENUINE** (an audit-integrity defect, now contained). Author decision: **GENUINE**, confirmed by the author on 2026-12-13, on the basis of the summaries.

## Gap account

What this work does **not** establish, for the author's judgment:

1. **There is no real authorization path (R1).** Since 2026-12-08 the system fails closed: no production record authorizes anything, so the system can never act on a real posting. There is still no way to establish that a human wrote a record. The offline supervised demonstrations use TEST fixtures, and they are not a real human authorization.
2. **The valid real path has never run.** No fresh evidence exists. The live refresh (G2), a real proposal and a real approval (G3) are all pending, so the success path is shown only with SEEDED or synthetic evidence.
3. **The expected outcomes are Claude's.** The evaluation cases, their expected outcomes and the code all come from one author (Claude). Agreement is consistency, not correctness. No person has checked a gate record against a job page.
4. **Sponsorship and clearance are unscreened for Greenhouse postings (R10).** The descriptions were never saved. Every such posting carries both flags, and nothing in the system claims eligibility.
5. **The text patterns are heuristics (R9).** Negation and hedge lists are not exhaustive, so wording outside them can still be misread. No real posting's outcome changed with C23.
6. **The chapter text was not available.** The register and the packet follow the author's list of requirements, not the chapter's own text.
7. **The review was not independent.** It was Claude reviewing Claude's work, with one subagent. An independent human review has not happened.
