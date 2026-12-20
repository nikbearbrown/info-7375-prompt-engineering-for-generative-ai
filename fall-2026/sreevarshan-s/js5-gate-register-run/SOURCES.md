# SOURCES.md — Job-Search Agent 5

Where the data in this repo comes from, and who did what. Kept current as the project changes.

## Data

| Source | Path | Used for |
|---|---|---|
| JS3 filter results (47 passed of 1779) | `eng_job_3/output/filter_results.json` → `inputs/js3/filter_results_passed.json` (passed rows; byte-identical to JS4's bundled subset) | The 47 postings evaluated |
| JS3 shortlist packet, six claims | `eng_job_3/output/shortlist_packet.json` → `inputs/js3/claim_labels.json` | Claim labels and their evidence fields for checks E3–E8 (decision Q4) |
| JS3 scorer | `eng_job_3/js3/scorer.py` → `inputs/js3/scorer.py` (byte copy) | Queue order only; not evidence |
| JS2 raw responses, fetched 2026-11-06 | `eng_job 2/output/raw/*.json` (three files) → `inputs/js2_raw/` (records of the 47; byte-identical to JS4's bundled subsets) | Titles, locations, URLs, Lever text |
| JS4 liveness run, 2026-11-30T16:59:42Z | `eng_job_4/output/liveness_results.json` → `inputs/js4/liveness_results.json` (byte copy) | Liveness (stale under the 72-hour rule) |
| Fictional persona Priya Nair | JS2 copy `eng_job 2/persona/priya-nair.profile.json` (from JS1 `Downloads/Eng_job/persona/`) → `inputs/candidate_scope.json` | Four scope fields only (needs_sponsorship, visa status, excluded roles, open to remote) under `candidate_ref`; no contacts, résumé, dates or location |

Since Phase 2 step 1 (commit 5536da1) these are bundled in `inputs/`, with original and bundled sha256, provenance and derivation for each file in `inputs/MANIFEST.json`. `python3 -m js5.bundle_inputs --check` re-derives them from the originals; `--verify` checks them without the sibling folders. JS1–JS4 have not been modified; their git status was clean at every check on 2026-12-07.

All posting data is public job-board data. No live network request has been made in JS5. Every committed output is either a dated real offline run on the bundled data (`output/runs/`, `output/audit.jsonl`, the real-clock parts of `output/eval/`) or a labelled SEEDED/TEST/synthetic demonstration (`output/demo/`, `output/controlled_failure/`, the seeded and synthetic parts of `output/eval/`).

## Who did what

### Claude (Claude Code)

- Inspected JS1–JS4 read-only on 2026-12-07, computed the file hashes in APPROVAL.md Section 0, and ran JS4's 179 tests on an isolated `git archive` copy (179 passed). Found the JS4 "Sr." seniority defect.
- Drafted APPROVAL.md v0.1 (413e6dc) at the author's direction. The author did not write it.
- Drafted ARCHITECTURE.md.
- Wrote APPROVAL.md v0.2 (69b6e61), applying the author's decisions. Changes beyond the decisions, made by Claude and listed in v0.2's version history for the author's review:
  - the check order (so the rule/label conflict check can fire, and liveness is judged last);
  - stale evidence defers only postings whose outcome depends on liveness;
  - invalidity rules 12 and 13;
  - the evaluation set restructure (title-rule and mechanism cases, N10b added, N7/P1 duplicate removed).
- Made the skip-rate predictions in APPROVAL.md 8.4 from a hand tally of the files (a scratch script, not gate code).
- Wrote APPROVAL.md v0.3 (d854340), applying the author's decisions D1–D3.
- Phase 2 step 1 (5536da1): wrote `js5/bundle_inputs.py`, built `inputs/` and its manifest, wrote all tests in `tests/`, and ran them (TEST_RESULTS.md). Choices Claude made and reported: claim objects are copied whole (including Claude's JS3 `proposed` value next to the author's `my_label`); ids are kept in their original type, not converted; `candidate_scope.json` holds four persona fields; the privacy rules (email, phone, forbidden text and key names, allowed file list) are Claude's.
- Phases A–J (2026-12-07/08), under the author's authorization to implement the offline system. Claude wrote all of the following; the author wrote none of it:
  - APPROVAL.md v0.4 and v0.5;
  - every module in `js5/` from `canonical.py` onward. `js5/refresh_liveness.py` is adapted from JS4's `js4/liveness.py`; JS4 is not imported or modified;
  - every test in `tests/`, `eval/cases.json` and its expected outcomes;
  - REGISTER.md, CONTROLLED_FAILURE.md, `evidence/claims.json`, the `packet/` documents, DECISION.md, SIGN_OFF.md, README.md, FRICTIONAL.md and TEST_RESULTS.md;
  - every committed output in `output/` (by running the code).
- Ran a critical review with one Claude subagent (read-only, scratch copies only). Reproduced findings R1 and R3 independently and fixed R2–R8 and R11–R15 (`packet/audit-note.md`). The review is Claude reviewing Claude's work; it is not independent.
- After the author's NARROW decision (2026-12-08), Claude wrote:
  - the failing tests (71af384), then the fixes (cdb8c2f): rule 16 fail-closed, C23 negation and hedge handling, C24 missing-text flags;
  - APPROVAL.md v0.6 and v0.7 (D5, C25: generic work-authorization wording becomes a hedge, by the author's policy decision; tests 86cb7f1 failing first, fix 1eab2b4);
  - the fabricated-record demonstration;
  - the updated audit-note status table, DECISION.md, SIGN_OFF.md and packet pages.

  Claude chose the negation and hedge pattern lists; they are not exhaustive. The fabricated production record in the demonstration was written by `js5.demo` (Claude's code) in a temporary folder and deleted.
- On 2026-12-13, at the author's request for rubric corrections, Claude wrote:
  - AUTHOR_REVIEW_DECISIONS.md and CONTROLLED_FAILURE_REVIEW.md, with proposed dispositions only;
  - `evidence/git_history_controlled_failure.json`, exported with read-only git commands;
  - RUBRIC_AUDIT.md and FINAL_SUBMISSION_READINESS.md;
  - corrections to REGISTER.md and the packet;
  - the first-person *sample* transfer reflection, marked as proposed wording.

  A read-only Claude subagent checked the packet and the register against the code on that date; it found R16 and the packet discrepancies listed in FRICTIONAL.md.
- Did not run `js5.refresh_liveness --live`, `js5.approve` against a real proposal, or any network request. Did not write any real approval record.
- Wrote this file.

### ChatGPT (OpenAI)

- Credited at the author's request for project planning, rubric analysis, review assistance and drafting (the author's statements, 2026-12-13). No ChatGPT output is identified in this repository's files or commits.

### Original JS1–JS4 work

- The 47 postings, labels, scorer, liveness run and fictional persona come from the author's earlier projects, JS1–JS4 (see Data above). They were made with the AI assistance recorded in those projects. JS5 copies them, records their hashes, and does not modify them.

### The author (Sreevarshan Sathiyamurthy)

- Set the task and the constraints (spec before code, no network, no approval before review).
- Reviewed the Phase 1 summary and supplied the decisions on Q1–Q6 and the choice of controlled failure on 2026-12-07 (APPROVAL.md Section 13). These are recorded as decisions. They are not a record that the author inspected each underlying source file.
- Approved APPROVAL.md v0.2 as the implementation specification on 2026-12-07 (stated by the author; not an approval of any posting), and supplied decisions D1–D3 (APPROVAL.md v0.3, section 13).
- Has not yet reviewed APPROVAL.md v0.3, ARCHITECTURE.md or the step 1 code, and has not run the tests.
- On 2026-12-07 authorized Claude to implement the offline phases A–J, stating that this is not approval of any posting, proposal, live refresh or final sign-off.
- Has not reviewed APPROVAL.md v0.3–v0.7, the code, the tests, the review findings or the packet (as far as this record shows).
- On 2026-12-08 stated that they had reviewed Claude's Phase A–J completion report, and decided NARROW (APPROVAL.md D4), with directions for R1, R9 and R10. That is recorded as a decision. It is not a record that the author reviewed the code, the tests, the 15 findings or the fixes.
- On 2026-12-08 supplied policy decisions D5 (rule 16 stays enabled; generic work-authorization wording is not evidence of ineligibility; no Greenhouse requests now; keep NARROW and SIGN_OFF withheld). They are recorded as decisions.
- On 2026-12-08 reported running the full test suite themselves in Terminal on their Mac: 446 passed in 13.87 s, 0 failed, 0 skipped (TEST_RESULTS.md). Claude wrote the tests; the author executed them. Running them is not a review of them.
- On 2026-12-13 stated that the course permits AI assistance and asked that ChatGPT be credited for project planning, rubric analysis and review assistance "where applicable". This is the author's statement. Claude has no record of those ChatGPT sessions and cannot say which parts they shaped; the author should confirm or narrow this line. The official rubric breakdown used in RUBRIC_AUDIT.md came from the author on that date.
- Has not, as far as this record shows, judged findings R1–R16, accepted the controlled-failure recovery, confirmed the sample reflection or signed SIGN_OFF.md. Each is PENDING. *(Written before the author's reply of 2026-12-13, below.)*
- On 2026-12-13:
  - **Classified findings R1–R16**: 13 GENUINE, 3 PARTIALLY GENUINE, 0 FALSE POSITIVE. The author stated they did this from the summaries and supporting reports, without inspecting every code change, reproducing every defect or writing the tests.
  - **Confirmed five answers** for the transfer reflection. Claude drafted the reflection's wording from those answers.
  - **Confirmed the final academic sign-off** as WITHHELD for production authorization, under the name Sreevarshan Sathiyamurthy and the date 2026-12-13.
  - **Described ChatGPT's role** as planning, rubric analysis, review assistance and drafting.
  - **Gave no specific review** of the controlled-failure recovery, gave no formal review of APPROVAL.md v0.3–v0.7 beyond the D1–D5 decisions, and did not accept the proposed register policies. These remain open. *(Kept as written.)*
  - Later on 2026-12-13, **reviewed the controlled-failure recovery summary** and judged the TEST-only recovery technically appropriate, acknowledging its limitations. They did not replay it, recompute the fingerprints or inspect every record. Claude wrote the summary and the technical checks.
- Is the only authorized approver. No approval of any proposal exists. Under NARROW no production record can authorize anything. The final academic sign-off is WITHHELD for production authorization (the author, 2026-12-13).
