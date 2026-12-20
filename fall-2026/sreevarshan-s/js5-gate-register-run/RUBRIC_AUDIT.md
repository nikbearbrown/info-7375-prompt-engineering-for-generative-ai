# RUBRIC_AUDIT.md: requirement-by-requirement status

*Prepared by Claude (Claude Code), 2026-12-13, against the official grading breakdown the author supplied on that date. Updated the same day after the author's final decisions (R1–R16 classifications, the reflection answers, and the WITHHELD sign-off).*

*The official assignment requirements are the breakdown below, which the author supplied. On 2026-12-13, after a fast-forward pull, the course checkout also contained the published brief and the week 15 assignment page:*

- `assignments/assignment-js5-the-gate-the-register-and-the-supervised-run.md`
- `assignments/15-supervised-capstone.md`

*Claude read both on 2026-12-13, which led to two changes:*

- **The sign-off now also appears in `README.md`**, because the assignment page names "The sign-off in `README.md`" as the Part 6 deliverable.
- **Part 3.4 was recorded as a risk.** It reads: "The recovery is shown, and someone other than the agent reviewed it (2 pts)". It was addressed later on 2026-12-13 by the author's summary-based review.

*The Chapter 14 and 15 chapter text itself was still not compared. That is a separate limitation.*

*Original note:* this replaces the 2026-12-08 checklist, which was built from the author's earlier requirement lists; that version is in Git history at e765e2c. It is not a grade. No score is predicted.

**Status meanings**

| Status | Meaning |
|---|---|
| **VERIFIED** | The named file, section, test or output exists, and Claude checked it on 2026-12-13 |
| **PARTIALLY VERIFIED** | Present, with a stated limit |
| **PENDING HUMAN JUDGMENT** | Needs the author's decision, review or confirmation |
| **BLOCKED** | Cannot be done until the author authorizes it |
| **NOT CHECKED** | Nobody has checked it |

## 1. Approval gate (14)

| Requirement | Status | Evidence |
|---|---|---|
| Written specification before implementation | VERIFIED | APPROVAL.md v0.1 (413e6dc) to v0.4 (6a2c4ea), all committed before the first gate code (8ddd3ca). Version history at the end of [APPROVAL.md](APPROVAL.md). The author approved v0.2 only; v0.3–v0.7 are PENDING HUMAN JUDGMENT |
| Exact proposal, scope and expiry | VERIFIED | APPROVAL.md 1.1–1.5 (24 h proposal expiry, 72 h evidence limit); `js5/canonical.py`; `tests/test_canonical.py` |
| Approval predicate and authorized reviewer | VERIFIED | APPROVAL.md 2.1–2.3, rules 0–16; reviewer is the author (Q5); `tests/test_approval.py`, `tests/test_narrow_r1_r9_r10.py` |
| Canonical fingerprint | VERIFIED | APPROVAL.md 3; golden vector `tests/test_canonical.py::test_golden_vector_digest`; independent `js5/check_fingerprint.py` |
| A changed proposal invalidates an old approval | VERIFIED | APPROVAL.md 4; `tests/test_canonical.py::test_changed_posting_id_with_identical_title_changes_fingerprint`; [CONTROLLED_FAILURE.md](CONTROLLED_FAILURE.md) |
| Refusal, deferral and escalation | VERIFIED | APPROVAL.md 5; `output/demo/` (stale record refused `[3, 8, 13]`, forged record refused `[16]`, no record gives defer); real runs (6 defer, 1 escalate); 10/10 mechanism cases |
| Adversarial evaluation with a strict skip rate of at least 50% | PARTIALLY VERIFIED | [eval/cases.json](eval/cases.json), 22 cases covering removed, location, authorization, senior, intern and keyword-only postings. 22/22 matched, 17/22 = 77.3%; the independent recount agrees (`js5/check_skip_report.py`). Limit: Claude wrote both the cases and the code |
| Attention budget | VERIFIED | APPROVAL.md 6; `tests/test_gate.py::test_attention_budget_defers_the_eleventh` |

## 2. Governance register (10)

| Requirement | Status | Evidence |
|---|---|---|
| Source-by-source data classifications | VERIFIED | [REGISTER.md](REGISTER.md) 1, corrected against the files on 2026-12-13; `tests/test_register.py::test_every_stored_data_file_has_a_register_row` |
| Storage, retention and deletion | PARTIALLY VERIFIED | REGISTER 1 paths are real. Retention and deletion are *proposed* (REGISTER 6), PENDING HUMAN JUDGMENT |
| Owners and pause authority | PARTIALLY VERIFIED | REGISTER 2. PAUSE scope corrected: it stops the supervised run only (`tests/test_review_fixes.py::test_pause_in_repository_root_applies_whatever_root`). The ownership rows are proposals except Q5 |
| Prohibited actions | VERIFIED | REGISTER 3, each with a test |
| Consent and contestation | PARTIALLY VERIFIED | REGISTER 4. No consent is claimed (`tests/test_register.py::test_register_states_the_fictional_candidate_and_no_consent`). The contest process is a proposal, PENDING HUMAN JUDGMENT |
| A responsible deferral example | VERIFIED | REGISTER 5; `output/runs/20261207T210137Z/` (stale evidence, so defer, and the question goes to the author) |

## 3. Controlled failure (12)

| Requirement | Status | Evidence |
|---|---|---|
| Prediction before triggering | PARTIALLY VERIFIED | aa6a603 is the parent of c540b48. The trigger code and outputs first appear in c540b48. Part 1 is unchanged (sha `e6c190b0…`) ([evidence/git_history_controlled_failure.json](evidence/git_history_controlled_failure.json)). Limits: the prediction was not blind, the commits are 82 s apart, and Git cannot prove the script was not drafted beforehand |
| Independent catcher | VERIFIED | `js5/check_fingerprint.py` (no `js5` imports): exit 0 on the original, exit 1 and `859aa7ea…` on the changed proposal. Rerun on 2026-12-13 |
| Actual triggered failure | VERIFIED | `output/controlled_failure/run/audit.jsonl`: `refused_by_gate`, `[1, 8, 9, 12]`, nothing written. Replayed by `tests/test_controlled_failure.py` |
| Observed result | VERIFIED | CONTROLLED_FAILURE.md Part 2: P1–P7 matched; `trace.json` |
| Reviewed recovery | VERIFIED (summary-based) | [CONTROLLED_FAILURE_REVIEW.md](CONTROLLED_FAILURE_REVIEW.md#authors-review-of-the-recovery-2026-12-13): the author, not the agent, reviewed the recovery summary on 2026-12-13 and judged the TEST-only recovery appropriate. They did not replay it or recompute the fingerprints. Claude's technical checks are in the same file |

## 4. Evidence graph, packet and audit (12)

| Requirement | Status | Evidence |
|---|---|---|
| Claim-to-evidence graph | VERIFIED | `evidence/claims.json`, `evidence/graph.json`, [EVIDENCE_GRAPH.md](EVIDENCE_GRAPH.md); `python3 -m js5.evidence_graph --check` reports 0 problems |
| Unsupported claim identified and removed | VERIFIED | U1 in EVIDENCE_GRAPH.md; `tests/test_evidence_graph.py::test_intentional_unsupported_example_is_removed_from_final_report` |
| All ten Chapter 15 documents | PARTIALLY VERIFIED | `packet/` holds all ten; `tests/test_check_links.py::test_all_ten_packet_documents_exist_and_cross_reference`. Limit: they were not compared with the Chapter 15 text, which is not in the project |
| Genuine working links | VERIFIED | `python3 -m js5.check_links`: 0 problems. A Claude subagent spot-checked the claims against their targets on 2026-12-13; the discrepancies it found were fixed in e9d5469 |
| Predicted weaknesses | VERIFIED | [packet/audit-note.md](packet/audit-note.md), "Expected weaknesses (recorded before the review)" |
| Reviewer findings | VERIFIED | R1–R15 (2026-12-07) and R16 (2026-12-13), each with evidence and a reproduced column. The reviewer was Claude, not independent |
| Author judgment of genuine versus false positives | VERIFIED (scope limited) | [AUTHOR_REVIEW_DECISIONS.md](AUTHOR_REVIEW_DECISIONS.md): the author confirmed 13 GENUINE, 3 PARTIALLY GENUINE (R5, R7, R14) and 0 FALSE POSITIVE on 2026-12-13. The judgment was based on summaries and supporting reports, not on inspecting every change; the file says so |
| Gap Account | VERIFIED | packet/audit-note.md, "Gap account" |

## 5. Decision and transfer reflection (6)

| Requirement | Status | Evidence |
|---|---|---|
| Ship, narrow, defer or stop | VERIFIED | NARROW, the author's decision D4, kept by D5 ([DECISION.md](DECISION.md)) |
| Reasons grounded in evidence | VERIFIED | DECISION.md evidence table (R1, stale evidence, missing descriptions) |
| One task delegated more readily | VERIFIED | [packet/transfer-reflection.md](packet/transfer-reflection.md): repetitive technical verification (the author's answer, 2026-12-13) |
| One task practised personally | VERIFIED | the same file: examining recommendations against their original evidence (the author's answer) |

## 6. Sign-off (6)

| Requirement | Status | Evidence |
|---|---|---|
| Named tests | VERIFIED | [SIGN_OFF.md](SIGN_OFF.md) "Checked", and the sign-off block in [README.md](README.md#sign-off--job-search-agent-5) (the assignment's deliverable location); every name resolves (`js5.check_links`). The official template asks for "my own tests"; these are Claude-written tests, and both files say so |
| Methods | VERIFIED | SIGN_OFF "How": the author's run, Claude-written tests, Claude's runs, independent implementations, seeded demos and AI review are listed separately |
| Gate clearances | VERIFIED | SIGN_OFF "Cleared by"; pending gates are named |
| Three or more genuine Not checked items | VERIFIED | SIGN_OFF lists 9 |
| Not claiming | VERIFIED | SIGN_OFF "Not claiming" |
| Signed or withheld with author name and date | VERIFIED | SIGN_OFF.md: "WITHHELD — Sreevarshan Sathiyamurthy — December 13, 2026", the author's confirmed decision |

## 7. FRICTIONAL.md (10)

| Requirement | Status | Evidence |
|---|---|---|
| Genuine attempts and difficulties | VERIFIED | [FRICTIONAL.md](FRICTIONAL.md), failures found by tests, review findings, R16 |
| What changed after failures | VERIFIED | each entry names its fix and commit |
| Human and AI contributions | VERIFIED | FRICTIONAL and [SOURCES.md](SOURCES.md): Claude Code (code, tests), Claude review and documentation, ChatGPT (planning, rubric analysis, review, drafting, per the author's statement), and the author's decisions, test run, classifications, reflection and sign-off |
| Accepted, modified and rejected recommendations | VERIFIED | FRICTIONAL, "Rubric correction pass", table |
| Learning and unresolved uncertainty | VERIFIED | "Unresolved" in FRICTIONAL.md; the learning is in the author-confirmed reflection |
| Dated entries traceable to commits, prompts and tests | PARTIALLY VERIFIED | Dates, commits and tests are given. Prompts are referred to as the author's decisions (Q1–Q6, D1–D5); the transcripts are deliberately not bundled |

## 8. GitHub and Canvas (10)

| Requirement | Status | Evidence |
|---|---|---|
| Correct folder | BLOCKED (push) | `fall-2026/sreevarshan-s/js5-gate-register-run/` in the course checkout. The copy and the local course commit are made from the final ZIP after it is built, so they are verified outside it (final report). Publishing waits on the author |
| Complete source and documentation | VERIFIED (ZIP) | ZIP inventory equals `git ls-files`, byte for byte (TEST_RESULTS.md) |
| Usable README | VERIFIED | [README.md](README.md) commands; they ran from the clean extraction |
| Exact Git commit | BLOCKED (push) | The course-repository commit hash is final only once the author pushes it |
| Matching ZIP | PARTIALLY VERIFIED | `~/Downloads/Sathiyamurthy_Sreevarshan_INFO7375_JS5.zip` rebuilt from the final commit. Matching it to the pushed folder can be checked only after the push |
| No sensitive files | VERIFIED | privacy scan, exclusion list and content grep (TEST_RESULTS.md) |
| Canvas submission details | BLOCKED | Comment template in [FINAL_SUBMISSION_READINESS.md](FINAL_SUBMISSION_READINESS.md); the author uploads |

## 9. Relative quartile (20)

NOT CHECKED. It depends on classmates' work and cannot be assessed here.
