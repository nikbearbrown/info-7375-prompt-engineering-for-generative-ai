# Sign-off — Job-Search Agent 5

*Drafted by Claude Code on 2026-12-13 from the records. I read and corrected it, and **signed it on 2026-12-13** (below). The signature is mine alone. Citations such as [C41] point to [the claim-to-evidence graph](claims/CLAIM-GRAPH.md).*

```text
Sign-off — Job-Search Agent 5
Checked:      which properties, by which of my own tests (name them)
How:          by hand / by a test I wrote before reading Claude's code /
              by recomputation / with Claude's help (say which parts)
Cleared by:   who cleared which gate
Not checked:  at least three real items
Not claiming: what this agent does not show
Signed or withheld: ____________ (name, date)
```

## Checked

**The tests were written by Claude Code, not by me** ([SOURCES.md](SOURCES.md)). "My own tests" below means the tests in this project that I ran and whose results are recorded. They all pass on Python 3.9.6 and 3.13.5 in a sandbox that denies the network, and 29 planted wrong versions are each caught [C33].

| Property | Checked by |
|---|---|
| **A yes binds to the exact proposal** (fingerprint, P2) | `test_key_order_does_not_matter_but_every_field_does`, `test_one_changed_posting_voids_the_old_approval`, `test_p2_the_confirm_prefix_must_match`; wrong versions WV1, WV4, WV21. Shown live in the controlled failure [C27] [C28] |
| **The gate accepts only approval records naming me, with the correct scope, expiry and batch size** (P1, P3, P4, P5) | `test_p1_only_the_allowed_approver`, `test_p3_scope_and_date_must_match`, `test_p4_expires_24_hours_after_approval`, `test_p4_never_outlives_the_proposal`, `test_p5_a_batch_has_at_most_ten_decisions`, `test_beyond_ten_items_are_deferred_counted_and_never_added`; WV2, WV3, WV5, WV11 |
| **Liveness at the moment of adding** (P7) | `test_listed_items_are_added`, `test_an_anthropic_404_is_confirmed_removed_and_refused`, `test_an_openai_item_missing_from_its_listing_is_deferred_not_removed`, `test_a_timeout_is_retried_once_then_deferred_never_reported_removed`, `test_never_more_than_fourteen_requests`; WV6, WV7. Live: 2 allow-listed GETs [C15] |
| **Refuse, defer and escalate are separate, and escalated items cannot be approved** | `test_escalated_items_cannot_be_approved_in_this_proposal`, `test_counts_keep_every_outcome_separate`, `test_unable_to_sponsor_is_escalated_not_skipped`, `test_export_control_eligibility_is_escalated`; WV13, WV14 |
| **Records are create-only, revocation erases nothing, review items are never "confirmed"** | `test_records_are_never_overwritten_and_duplicates_are_not_added`, `test_revocation_invalidates_without_erasing`, `test_a_review_item_is_never_labeled_confirmed`, `test_every_write_is_logged`; WV10, WV12 |
| **The agent cannot approve itself** | `test_the_proposal_step_has_no_path_to_approval_records`; WV15 |
| **The pause fails closed** | `test_every_entry_point_refuses_while_paused`, `test_fail_closed_when_the_pause_state_cannot_be_read`; WV8, WV9 |
| **No test or check reaches the network** | `test_this_test_process_cannot_connect`, `test_a_child_python_process_inherits_the_guard`, plus the sandbox; every blocked attempt went to 127.0.0.1 [C33] |
| **The controlled failure and its recovery** | the 15 tests in `tests/test_pm1.py`; WV17–WV24; the 24 post-trigger and 17 post-recovery checks [C32] |
| **The evaluation's rules** (labels first, skips counted alone, LIVE cases by rule) | `test_refuses_until_every_case_has_my_label`, `test_skip_rate_counts_only_skips_and_lists_disagreements`, `test_my_labeled_rows_stay_byte_identical_and_the_file_stays_lf`; the 7 evaluation wrong versions |
| **Every report claim points to a record** | `claim_graph_check.py` (0 FAIL) and `tests/test_claim_graph.py`; WV25–WV29; the link check (0 broken) |

## How

- **By hand (mine):**
  - my 10 batch-1 decisions, after reading the postings and Claude's review of them;
  - my 53 evaluation labels and reasons;
  - my recovery decision in the PM1 copy;
  - my audit predictions;
  - my verdict on each of the 14 review findings.
- **By a test I wrote before reading Claude's code:** **none.** Every test was written by Claude Code. My independent inputs were the policy (APPROVAL.md, written before any gate code [C01]), the labels and the decisions.
- **By recomputation:**
  - the proposal fingerprint, recomputed outside the gate before the live apply, and again with a serializer that does not use `json.dumps` (probe 3);
  - every claim's record, re-read by `claim_graph_check.py`;
  - byte-level comparisons of the evaluation build and the PM1 copies against git and the genuine records.
- **With Claude's help:**
  - Claude Code wrote all the code, tests and checkers, and drafted the documents, including this sign-off and the drafts of my Gap Account, transfer reflection and FRICTIONAL entries.
  - Claude ran the gate's live apply, the PM1 trigger and recovery, the evaluation scoring, the independent review and the checks, each after my explicit approval.
  - I ran the live run myself and made every commit.

## Cleared by

| Gate ([packet/gates.md](packet/gates.md)) | Cleared by | Record |
|---|---|---|
| O1 Predictions before the work, O2 APPROVAL.md before the gate code, O3 pre-run packet before the code | Me | Commit order [C01] [C02] |
| L1 The live run | Me (I ran it) | 2026-12-12 19:24:54 EST [C03] |
| A1 Approval of a shortlist item | **Me only** | Approval 1 [C13] |
| A2 Liveness at apply time | The gate (P7) | 2026-12-12 19:50 ET [C16] |
| X1 Escalation | The agent flagged it; **no advice recorded** | L06 stays escalated (REGISTER, Deferral) |
| E1 Evaluation labels before the evaluation run | Me | [C19] |
| F1 Premortem before the trigger | Me | [C25] |
| R1 Audit predictions before the review | Me | [C42] |
| PA Pause | Never used | — |
| P1 Publishing | Me, when I push | Pending |
| S1 Sign-off | **Me: signed, NARROW, 2026-12-13** | This file |

## Not checked

1. **Who ran `approve.py`.** `--confirm` binds an approval to the proposal version, not to a person; nothing verifies identity [C35: unsupported].
2. **Whether the shortlist is still right.** The two postings were live when added (19:50 ET, December 12) and have not been checked since [C16]. The gate would not remove them after a later refusal, a removal or until the next apply after a revocation; unresolved [C41].
3. **Authorization wording beyond the ten phrases I probed.** Four of them already match nothing; unresolved [C40].
4. **Personal names inside free-text descriptions.** Email addresses and phone numbers were scanned for (0 found) [C43]; names were not.
5. **Whether OpenAI's missing postings were removed.** There is no lookup endpoint for OpenAI [C36: unsupported].
6. **What P7 actually saw.** The gate kept only which posting IDs each listing contained, not the listing or its hash (review F8).
7. **That a resume is always recorded.** Deleting `config/PAUSED` by hand resumes without a log entry (review F10).
8. **The pinned JS2–JS4 code,** beyond its own tests and the sha256 pins.
9. **What Anthropic keeps** of the review copy sent to the independent reviewer.

## Not claiming

- **That Priya Nair is eligible for any role**, or any legal answer about export control or sponsorship [C37: unsupported].
- **That the evaluation shows the agent's judgments are correct.** 53 of 53 agreement is consistency with my labels on a stratified set [C38: unsupported].
- **That the shortlist is a current, automatically maintained list of approvals** [C41].
- **That the controlled failure shows behavior under a real employer's change.** It was SYNTHETIC, on copies [C26].
- **That the independent review was independent of the model that built the work** ([audit-note.md](packet/audit-note.md), Gap Account).
- **That the agent may apply, email, message, log in or contact anyone.** It never did, and my decision does not permit it ([transfer-reflection.md](packet/transfer-reflection.md)).

## Signed or withheld

Signed or withheld: SIGNED — NARROW
Signed by: Yash Saraf
Date: December 13, 2026

Scope: Supervised public-job collection and proposal generation only.

Restrictions: No reliance on shortlist currency, no automatic
approval, no eligibility decisions, no applications, and no
employer contact.
