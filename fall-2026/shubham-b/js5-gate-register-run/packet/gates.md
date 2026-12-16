# Gates

> **Draft assembled by Claude (Claude Code, Opus 5.5) on 2026-12-13** from the code, tests and records linked below. Not yet reviewed by Shubham Bagwe.

The rules are the owner's: [APPROVAL.md](../APPROVAL.md) v0.4, written and committed before the gate code ([claim C-07] covers the commit order of the prediction file in the same commit, `60b636a8`). The gate code ([`gate.py`](../src/job_search_agent/js5/gate.py), [`__main__.py`](../src/job_search_agent/js5/__main__.py)) and its tests ([`tests/js5/test_gate.py`](../tests/js5/test_gate.py)) were written by Claude to that specification. The owner's test table T1–T10 is [APPROVAL.md §6](../APPROVAL.md#6-minimum-test-cases-before-approval-can-be-enabled); each row became one or more tests. The owner ran the full suite with a saved JUnit record ([claim C-11]).

## The gates, in the order a posting meets them

| # | Gate | Rule | Code | Tests | In this run |
|---|---|---|---|---|---|
| G1 | Filter | JS3 v0.3 keeps a posting whose score is at least 7 ([FILTER.md §1](../FILTER.md#1-the-filter)) | [FILTER.md](../FILTER.md), `score` in JS3 | JS3 suite | kept 38 of 1092 ([claim C-01], [claim C-02]) |
| G2 | Location and authorisation | C3 contradicted → REFUSE; C5 explicit no-sponsorship → REFUSE; C5 conflicting → ESCALATE; C5 silence → UNKNOWN, disclosed | `authorization`, `gate_outcome` | T5, T6, T7, `test_real_c5_rule_*` | all 10 proposed postings C5 UNKNOWN ([claim C-14], [artifact.md](artifact.md)) |
| G3 | C4 experience | **Not a gate**, by the owner's choice ([APPROVAL.md §2.1](../APPROVAL.md#21-deliberate-c4-limitation)) | none | T8 (`test_t8_c4_contradiction_alone_does_not_refuse`) | C4 contradictions passed through and were disclosed ([artifact.md](artifact.md)) |
| G4 | Attention budget | top 10 eligible postings in the proposal, the rest queued NOT REVIEWED | `build_proposal`; `blockers` refuses a proposal over 10 | `test_more_than_10_postings_refused` (the refusal; the top-10 split itself is shown by the record, not a test) | 10 proposed, 28 queued ([claim C-02]) |
| G5 | Board coverage and fetch age | all four boards complete; fetch at most 2 h old | `blockers` | T4, `test_fetch_older_than_2h_defers` | all four complete; approval within 2 h of the fetch ([claim C-04]) |
| G6 | Independent verification | a checker that imports nothing from the agent re-fetches the boards, recomputes the fingerprint, and must be at most 1 h old; missing posting → REFUSE, unknown → DEFER | [`js3_liveness.py`](../scripts/js3_liveness.py) `check_proposal`; `verification_blockers` | T3 (both), `test_verification_older_than_1h_defers`, `test_no_verification_defers`, `test_checker_*` | 10/10 listed ([claim C-03]); stale posting caught in the isolated failure ([claim C-10]) |
| G7 | Fingerprint binding | SHA-256 of the proposal content; any material change means a new fingerprint and the old approval no longer counts | `fingerprint`, `status` | T9 (both), T10 | the checker's recomputed fingerprint matched ([claim C-03]) |
| G8 | Human approval | only the owner, only at a real terminal, retyping the first 8 fingerprint characters | `_interactive`, `cmd_approve` | T1 (both), T2 (both) | **cleared by Shubham Bagwe** at 21:23:08 UTC ([claim C-04]) |
| G9 | Expiry, supersede, revoke | approval ends after 24 h, when a newer proposal exists, or on `revoke` | `status`, `newer_proposal` | `test_approval_expires_after_24_hours`, `test_newer_proposal_supersedes`, `test_revoke_ends_approval` | approval valid until 2026-12-14 21:23:08 UTC ([claim C-04]) |
| G10 | Decision log | append-only, each line holds the SHA-256 of the previous one; owner records keep the tty, not the OS login | `append_decision` | `test_decision_log_is_hash_chained`, `test_owner_records_carry_no_os_login` | 3 human records, chain intact ([claim C-05]) |

## Who cleared which gate

- **G1, G2, G4–G7, G9, G10:** cleared by code, with records in [evidence.md](evidence.md). The checker for G6 is the independent check.
- **G3:** not a gate. C4 is disclosed on the review page and judged by the owner when approving.
- **G8:** cleared by Shubham Bagwe, at his terminal ([claim C-04]). The terminal check is friction, not authentication: `status` trusts any `APPROVE` line from `actor: human` with the owner as approver, and the tests create such lines without a terminal (weakness 5).
- **Recovery decisions** in both controlled failures: Shubham Bagwe, `decide refuse` ([premortem.md](premortem.md)).

## Known weaknesses (found while building and running, not fixed during the run)

1. **Queued postings don't affect the checker's outcome.** In the pre-registered failure, the checker found the planted posting missing, but because it sat in the NOT REVIEWED queue the outcome stayed `ok` and the gate allowed approval ([claim C-08]).
2. **The owner's refuse, defer and escalate decisions gated nothing.** After the owner's `decide refuse --key`, `status` on that proposal still reported only the proposal-level state, and neither `approve` nor `status` read the decision; it was only in the log ([`decisions.jsonl`](../data/js5/decisions.jsonl)). Fixed after the review (below).
3. **An empty approval reason is accepted.** The owner typed a reason; the code would have recorded `""`.
4. **C4 is disclosed, not gated**, so the §5.5 hard negative was proposed and approved ([artifact.md](artifact.md), [claim C-06]).
5. **The terminal check is friction, not authentication** ([APPROVAL.md §2.3](../APPROVAL.md#23-terminal-confirmation-is-friction-not-authentication)): anything that can fake a pseudo-terminal could approve, and anything that can write to `decisions.jsonl` could append an `APPROVE` line, since records are hash-chained but not signed.

## Fixed after the 2026-12-13 review

Shubham Bagwe decided to fix these code findings after the [fresh review](../docs/js5/REVIEW_2026-12-13.md) and to disclose the fixes. Claude made the changes. **Every run, proposal, verification, failure record and decision on file predates them and was produced by the code as it was then.** None of those records was changed.

| Finding | What changed | Tests |
|---|---|---|
| F2 | `blockers` and `status` now read the owner's `REFUSE`, `DEFER` and `ESCALATE` decisions for the fingerprint: one on the whole proposal or on a posting in it blocks `approve` and invalidates an approval (APPROVAL.md §3.4, §4). APPROVAL.md v0.4 does not say how an escalation is resolved; by the owner's decision after the review, an `ESCALATE` or `DEFER` holds until he records `decide resolve` on the same posting (or the whole proposal), and a `REFUSE` is never resolved (the way forward is a new proposal). A hold that appears after an approval ends it even once resolved, so the owner must approve again. A decision on a NOT REVIEWED posting holds nothing. | `test_owner_refusal_of_a_proposed_posting_blocks_approval`, `test_owner_defer_blocks_approval`, `test_owner_escalation_after_approval_invalidates_it`, `test_escalation_blocks_until_the_owner_resolves_it`, `test_a_refusal_cannot_be_resolved`, `test_escalation_after_approval_stays_invalidating_once_resolved`, `test_decision_on_a_queued_posting_holds_nothing`, `test_gate_refusal_records_do_not_hold` |
| F3 | The checker now also compares work arrangement, compensation and employment type, and reports an authorization change: a quoted sponsorship sentence that is gone, or a plain refusal of sponsorship on a posting not already marked as refusing it. It requests the same list URLs as the agent, so pay and job text are included. Replayed offline on both saved runs, it reports no changed field for any of their postings (the last test in this row). | `test_checker_reports_a_pay_change`, `test_checker_reports_new_no_sponsorship_text`, `test_checker_finds_no_change_in_the_runs_own_saved_fetch` (both runs) |
| F10(a) | `approve` takes the time again after the owner types, and rechecks every blocker before recording. | `test_blockers_are_rechecked_after_the_owner_types` |
| F10(c) | `decide revoke` no longer takes `--key`: an approval covers the whole proposal, so revoking one posting was ambiguous. `decide refuse --key` holds one posting. | `test_revoke_takes_no_key` |
| F10(b) | `status` counts an `APPROVE` only when the approver is the owner (APPROVAL.md §2 item 2). | `test_approve_record_from_anyone_but_the_owner_does_not_count` |
| F6 | A planted fixture's `fetch.json` now marks every board `seeded: true` and hashes the bytes the fixture actually holds; a seeded proposal's review page opens with a SEEDED FIXTURE line. The two failure proposals on file predate this: their `content.fetch` blocks were copied from the live run and do not describe the fixture bytes, and their review pages carry no seeded label. | `test_planted_fixture_is_labelled_seeded_with_true_hashes` |
| F8 | The C3-contradicted → REFUSE branch now has a test (the code was unchanged). | `test_c3_contradicted_refuses` |
| F1 | `trigger` and `scripts/claim_graph.py` now name committed files as `rev:./path`, so both work when the folder is not the repository's top level, as in the course repository. | `test_committed_file_is_read_relative_to_the_root` |

Commit references in the packet now name this repository's commits (review F1). One record keeps an older id: the `source` field of [`data/js5/eval_set.json`](../data/js5/eval_set.json) gives the prediction commit as `c850ab8`, the id it had before the files were copied into this repository; here that commit is `60b636a8`. The file is the input to the recorded eval, so it is left unchanged. For the same reason, both failure records keep the `prediction_commit` the trigger stamped at the time (`c850ab8e…`); the prediction file itself is checked against this repository's history by [claim C-07].

Still open: weakness 1 (a queued posting doesn't change the checker's outcome), weakness 3 (an empty reason is accepted), and the corrected proposal of FAILURE_PREDICTION.md steps 12–13 (review F7; see [premortem.md](premortem.md#procedure-steps)).
