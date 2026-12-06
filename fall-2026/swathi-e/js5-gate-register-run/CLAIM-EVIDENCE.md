# JS5 — Claim-to-Evidence Graph

**Built:** December 3, 2026, by Claude Code (Opus 5.5) at Swathi's request, offline (no network). The claims are Swathi's wording, unchanged. Every cited record was opened and checked against its claim; no missing evidence was filled in.

**Paths** are relative to `fall-2026/swathi-e/js5-gate-register-run/` unless they start with `fall-2026/`. **Commits** are on branch `js5-gate-register-run-swathi-e`; `07bf7f9a` is the JS4 commit on `js4-plan-evidence-memory-swathi-e`.

**Evidence types** (Chapter 15): code inspection, deterministic fixture output, model output, human observation, external product behaviour. No claim below rests on model output.

## Claims

| # | Claim | Status | Supporting record | Evidence type | Limitation |
|---|---|---|---|---|---|
| 1 | My November 28 run evaluated 1,660 postings from Databricks and Stripe. | SUPPORTED (historical data only) | `evidence/run-records/nov28-run-record.json` (`postings`: 1,660 entries; `verdict_counts`: databricks 889, stripe 771; `sources`: boards `databricks` and `stripe`, requested 2026-11-28 22:54:25–26 UTC), commit `fb0143ad` (phrase evidence added in `69cc4f1c`); test `test_evaluation_set.SkipRateTests.test_full_nov28_run` (`evaluated` = 1660) | External product behaviour (the boards' November 28 listing responses); deterministic fixture output (the unchanged JS4 filter re-run offline on those saved responses) | The record is a JS5 offline re-derivation (`record` field) of JS4 run `c7-live-2026-11-28`, with source sha256 values checked against JS4's report (`sha256_matches_js4_report`). It describes the November 28 listings only, not the boards today. |
| 2 | My agent skipped 1,644 of those postings, which is 99.0%. I counted rejected and not-shortlisted postings as skips and kept the 15 "I cannot tell" results separate. | SUPPORTED (historical data only) | `nov28-run-record.json` `verdict_counts` (rejected 875 + 767 = 1,642; not shortlisted 1 + 1 = 2; "I cannot tell" 13 + 2 = 15); `agent/gate.py` `skip_rate` (a skip is "rejected" or "not shortlisted"); test `test_evaluation_set.SkipRateTests.test_full_nov28_run` (`skipped` 1644, `cannot_tell` 15, rounded rate 99.0); `APPROVAL.md` section 5.2; commits `fb0143ad`, `aed97bf7` (test), `69cc4f1c` (`skip_rate`) | Deterministic fixture output; code inspection | A "skip" is a filter verdict in the replay, not an action the agent took on a live board. 1,644 / 1,660 = 99.04%, reported to one decimal. |
| 3 | In my evaluation set, 7 out of 10 evaluated postings were skipped, or 70%. Two additional dead postings were not evaluated because they were absent from the November 28 listings. | SUPPORTED (historical data only) | `APPROVAL.md` section 5.1 table (cases 1–2 in category "Dead"; cases 3–12 evaluated) and 5.2, commit `9bbce585`; tests `test_evaluation_set.SkipRateTests.test_evaluation_set` (`skipped` 7, `evaluated` 10, `not_evaluated` 2, rate 0.7), `CaseTableRecordTests.test_cases_1_and_2_absent_from_nov28_listing`, `test_cases_1_and_2_lookup_404_after_a_passing_control`; `nov28-run-record.json` `k1.boards[].lookups` (HTTP 404 for 6709301002 and 6606581, each board's positive control 200); commit `aed97bf7` | Deterministic fixture output; external product behaviour (the November 28 direct lookups) | "Dead" is APPROVAL.md 5.1's category name. The record shows absence from the listing and an HTTP 404 after a passing control on November 28, which APPROVAL.md section 4 treats as evidence against availability "without claiming they are definitely closed" (test `test_cases_1_and_2_never_claim_definitely_closed`). The `k1` lookups were copied from JS4's report at `07bf7f9a`, not re-run. |
| 4 | The November 28 run produced only one shortlisted posting: Stripe 8128744, with a score of 5. | SUPPORTED (historical data only) | `nov28-run-record.json` (exactly one posting with `verdict` "shortlisted": board `stripe`, `posting_id` "8128744", `score` 5), commit `fb0143ad`; tests `test_evaluation_set.CaseTableRecordTests.test_case_12_shortlisted_score_5`, `test_attention_budget.Nov28QueueTests.test_proposal_contains_only_8128744` | Deterministic fixture output | Says nothing about whether the posting is available now (see claim 14). |
| 5 | My approval gate checks the exact proposal using a SHA-256 fingerprint, so a changed posting cannot reuse an earlier approval. | SUPPORTED | `agent/gate.py` `fingerprint`, `canonical_json`, `check_use` (`fingerprint_mismatch` → REFUSE), commit `69cc4f1c`; tests `test_fingerprint.FingerprintTests.test_fingerprint_is_sha256_of_the_canonical_json`, `test_one_posting_field_change_gives_a_new_fingerprint`, `test_approval_lifecycle.FoolingTests.test_f1_changed_posting_reusing_the_old_approval_is_refused`; passing in `evidence/test-runs/C4-green-run.txt` | Code inspection; deterministic fixture output | Covers only the fields placed in the proposal. Tested with the November 28 record and SEEDED fixtures; the gate has not been used on a new real run. |
| 6 | My gate requires an approval naming the project owner and checks the 24-hour approval limit and 48-hour source-data limit. It checks the approver string but cannot verify who actually provided the approval. | SUPPORTED | `agent/gate.py` `OWNER` = "Swathi (project owner)", `approve` (`not_owner` → REFUSE), `check_use` (EXPIRED at 24 hours; DEFER for data over 48 hours), `APPROVAL_VALIDITY`, `MAX_DATA_AGE`, commit `69cc4f1c`; tests `test_approval_lifecycle.ApproverTests.test_claude_and_the_agent_cannot_approve`, `ExpiryAndDataAgeTests` (6 tests), `test_decisions.Decision3BoundaryTests`; README.md decisions 1 and 3 | Code inspection; deterministic fixture output | The approver check is a string comparison: there is no signature or authentication, so anyone who can call the gate can type the owner string. The time limits are tested mostly under the labelled simulated clock. |
| 7 | My gate can REFUSE, ESCALATE or DEFER a proposal instead of automatically approving it. | SUPPORTED | `agent/gate.py` `decide` and `approve` (an approval event only when the outcome is APPROVABLE and the owner approves the exact fingerprint), commit `69cc4f1c`; tests `test_decision_order.SeededFixtureTests.test_pair_a_escalates`, `test_escalated_proposal_cannot_be_approved`, `test_restriction_only_is_refused`, `DecisionOrderTests` (8 tests), `test_evaluation_set.CaseGateOutcomeTests.test_cases_10_and_11_deferred_not_refused` | Code inspection; deterministic fixture output | ESCALATE has been exercised only with SEEDED fixtures (Pair A and Pair B); 0 of the 1,660 November 28 postings match any section 5.5 phrase. |
| 8 | I set an attention budget of five items per review session. Additional items are recorded rather than silently dropped. | PARTLY SUPPORTED | `APPROVAL.md` section 6.1 (commit `9bbce585`); `agent/gate.py` `REVIEW_BUDGET` = 5 and `plan_review_session`, commit `69cc4f1c`; tests `test_attention_budget.EightItemTests` (5 presented, 3 deferred, `test_none_dropped`, `test_deferred_items_keep_id_reason_timestamp_and_status`), `Nov28QueueTests.test_first_session_presents_5_and_defers_11` | Code inspection; deterministic fixture output | **Not recorded:** a saved record of deferred items. `plan_review_session` returns the deferred items (with ID, reason, timestamp and status) in the session result it hands back, but writes nothing to a file or the audit log, and no review session has been run or saved outside the tests. |
| 9 | I wrote and committed the gate tests before implementing the gate. The original RED run contained 95 tests, with 12 passing and 83 raising NotImplementedError. | PARTLY SUPPORTED | Commit `aed97bf7` (tests, with `agent/gate.py` as stubs only: 25 `raise NotImplementedError`), before `69cc4f1c` (implementation); `evidence/test-runs/C3b-red-run.txt` ("Ran 95 tests"; 12 tests `ok`; 83 tests error, every traceback a `NotImplementedError`) | Deterministic fixture output; code inspection (repository history) | **Not recorded as stated:** "I wrote". The test file headers say "Written by Claude Code (Opus 5.5) on 2026-12-03 from APPROVAL.md (commit 9bbce585)", so the record shows the tests derived from Swathi's APPROVAL.md and committed by her account, not written by her. The commit order and counts are supported. The log's summary line reads `FAILED (errors=89)` because unittest counts subtest errors separately; per test it is 83. |
| 10 | After implementation and the documented test correction, my full gate test suite passed all 130 tests. | SUPPORTED | `evidence/test-runs/C4-green-run.txt` ("Ran 130 tests", "OK", 0 skipped), commit `69cc4f1c`; README.md "Test changes after the red run" (the setup change to `test_approval_lifecycle.PendingTests.test_approving_another_proposal_leaves_this_one_pending`) | Deterministic fixture output | One test (`test_case_12_description_has_no_section_5_5_phrases`) reads the local November 28 raw file; it passed here but will skip once that file is deleted. The 130 include 7 decision-11 tests added after the first C4 pass. |
| — | Update (Dec 5, 2026): after the C9/C9b corrections the suite is 144 tests, all passing (evidence/test-runs/C9b-green-run.txt, commit dc30f6a6). The claim above is unchanged as written on Dec 3. | — | — | — | — |
| 11 | In my controlled failure, the original filter shortlisted SEEDED posting 9000003 with score 8 and R6 pass, even though the posting contained an employer-sponsorship restriction. | SUPPORTED (SEEDED only) | `evidence/runs/c5-controlled-failure/report.json` `part_a_filter_only` (`verdict` "shortlisted", `score` 8, `R6` "pass", `in_filter_only_proposal` true) and `selection_check`; `report.md` "Part A"; `run.py`; `fixtures/authorization_seeded.json` case `restriction_only_1`; commit `044593d8` | Deterministic fixture output | A fictional SEEDED posting, run once with the real clock. It shows the weakness in R6's wording; it does not show how often real postings have it. |
| 12 | The JS5 gate detected that restriction and returned REFUSE. The audit record contains one refusal event and zero approvals. | SUPPORTED (SEEDED only) | `evidence/runs/c5-controlled-failure/audit.jsonl` (1 line: `event` "refusal", `outcome` "REFUSE", reason `authorization_restriction`); `report.json` `part_b_with_gate` (`matched_phrases`, `approval_events_in_log` 0); `report.md` "Owner review" (Swathi's dated review); commit `044593d8` | Deterministic fixture output; human observation (owner review) | SEEDED only, exact phrase match. Other wording could still be missed, and the gate's phrase check shares the JS3 HTML-to-text helper with the filter (PREMORTEM.md section 2). |
| 13 | My data inspection found recruiter names in historical raw responses. The November 28 raw files belong to JS4, remain local and were never committed. I documented the historical privacy issues and planned deletion by December 28, 2026. I have not deleted the files or requested external guidance. | SUPPORTED | `REGISTER.md` section 1 table (November 28 raw responses: "17 recruiter-name mentions (2 people)", "Local only", "Never committed; ignored by git", "Planned deletion by December 28, 2026. Not deleted yet"; JS3 committed raw responses with 8 and 11 mentions), section 5 "Human review status: … have not requested external guidance", commit `27277f69`; repository check on December 3, 2026: `git log --all` shows 0 commits touching `fall-2026/swathi-e/js4-plan-evidence-memory/evidence/live-raw/`, the folder is excluded by `.git/info/exclude`, and its 8 files are still present locally | Human observation (REGISTER.md, from the read-only inspection of December 2, 2026); code inspection (repository and file check) | "Never committed" is checked against this clone's refs only. "Not requested external guidance" is Swathi's own statement in REGISTER.md and cannot be checked from files. The read-only inspection was carried out by Claude Code at Swathi's request (REGISTER.md marks its results FACT). |
| 14 | Stripe posting 8128744 is still live and available today. | UNSUPPORTED | None. In `nov28-run-record.json` it appears only in the November 28 listing; it is not among the `k1` direct lookups (only 6709301002, 6865698002, 6606581 and 7337544, plus controls 4513122002 and 5416444). JS4's report at `07bf7f9a` lists it only in `k4_diff` and `unresolved_claims`. | — | No current evidence: no lookup was made after November 28 and none in JS5 (no network). Removed from the final report (below). |

## Graph

```mermaid
graph LR
  C1["1 · 1,660 postings"] --> RR["nov28-run-record.json<br/>fb0143ad / 69cc4f1c"]
  C2["2 · 1,644 skipped, 99.0%"] --> RR
  C2 --> SR["gate.skip_rate +<br/>SkipRateTests.test_full_nov28_run"]
  C3["3 · 7 of 10 skipped, 2 absent"] --> AP["APPROVAL.md 5.1–5.2<br/>9bbce585"]
  C3 --> ES["test_evaluation_set<br/>aed97bf7"]
  C3 --> K1["run record k1 lookups<br/>copied from JS4 07bf7f9a"]
  C4["4 · only 8128744, score 5"] --> RR
  C4 --> ES
  C5["5 · SHA-256 fingerprint"] --> GATE["agent/gate.py<br/>69cc4f1c"]
  C5 --> FT["test_fingerprint +<br/>FoolingTests.test_f1"]
  C6["6 · owner, 24h, 48h"] --> GATE
  C6 --> AL["test_approval_lifecycle<br/>ApproverTests, ExpiryAndDataAgeTests"]
  C7["7 · REFUSE / ESCALATE / DEFER"] --> GATE
  C7 --> DO["test_decision_order"]
  C8["8 · budget of five<br/>(PARTLY SUPPORTED)"] --> GATE
  C8 --> AB["test_attention_budget"]
  C9["9 · tests before code, 95/12/83<br/>(PARTLY SUPPORTED)"] --> RED["C3b-red-run.txt<br/>aed97bf7"]
  C10["10 · 130/130 pass"] --> GREEN["C4-green-run.txt<br/>69cc4f1c"]
  C10 --> RM["README.md test change"]
  C11["11 · filter shortlisted 9000003"] --> C5R["c5-controlled-failure<br/>report.json, report.md, run.py<br/>044593d8"]
  C12["12 · gate REFUSED, 1 refusal"] --> C5R
  C12 --> AJ["audit.jsonl<br/>044593d8"]
  C13["13 · recruiter names, local, deletion planned"] --> REG["REGISTER.md<br/>27277f69"]
  C13 --> GIT["git log + .git/info/exclude<br/>checked 2026-12-03"]
  C14["14 · 8128744 live today<br/>UNSUPPORTED, removed"] -.-> NONE["no current evidence"]

  classDef partly fill:#fff3cd,stroke:#b8860b,color:#000;
  classDef unsupported fill:#f8d7da,stroke:#b00020,color:#000,stroke-width:2px,stroke-dasharray:5 3;
  class C8,C9 partly;
  class C14,NONE unsupported;
```

Yellow nodes are PARTLY SUPPORTED; the red dashed node is UNSUPPORTED.

## Removed orphan claim

**Claim 14:** "Stripe posting 8128744 is still live and available today."

**Status:** UNSUPPORTED.

**Reason:** there is no current evidence. Posting 8128744 was in the November 28 Stripe listing, but it was never looked up directly: the November 28 direct lookups covered four other postings and two positive controls, and JS5 has made no network request. A November 28 listing does not show availability today.

**This claim was removed from the final report.**
