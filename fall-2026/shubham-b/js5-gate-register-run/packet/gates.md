# Gates

> **Draft assembled by Claude (Claude Code, Opus 5.5) on 2026-12-13** from the code, tests and records linked below. Not yet reviewed by Shubham Bagwe.

The rules are the owner's: [APPROVAL.md](../APPROVAL.md) v0.4, written and committed before the gate code ([claim C-07] covers the commit order of the prediction file in the same commit, `c850ab8`). The gate code ([`gate.py`](../src/job_search_agent/js5/gate.py), [`__main__.py`](../src/job_search_agent/js5/__main__.py)) and its tests ([`tests/js5/test_gate.py`](../tests/js5/test_gate.py)) were written by Claude to that specification. The owner's test table T1–T10 is [APPROVAL.md §6](../APPROVAL.md#6-minimum-test-cases-before-approval-can-be-enabled); each row became one or more tests. The owner ran the full suite with a saved JUnit record ([claim C-11]).

## The gates, in the order a posting meets them

| # | Gate | Rule | Code | Tests | In this run |
|---|---|---|---|---|---|
| G1 | Filter | JS3 v0.3 keeps a posting whose score is at least 7 ([FILTER.md §1](../FILTER.md#1-the-filter)) | [FILTER.md](../FILTER.md), `score` in JS3 | JS3 suite | kept 38 of 1092 ([claim C-01], [claim C-02]) |
| G2 | Location and authorisation | C3 contradicted → REFUSE; C5 explicit no-sponsorship → REFUSE; C5 conflicting → ESCALATE; C5 silence → UNKNOWN, disclosed | `authorization`, `gate_outcome` | T5, T6, T7, `test_real_c5_rule_*` | refused 0, escalated 0; all 10 proposed postings C5 UNKNOWN ([artifact.md](artifact.md)) |
| G3 | C4 experience | **Not a gate**, by the owner's choice ([APPROVAL.md §2.1](../APPROVAL.md#21-deliberate-c4-limitation)) | none | T8 (`test_t8_c4_contradiction_alone_does_not_refuse`) | C4 contradictions passed through and were disclosed ([artifact.md](artifact.md)) |
| G4 | Attention budget | top 10 eligible postings in the proposal, the rest queued NOT REVIEWED | `build_proposal`; `blockers` refuses a proposal over 10 | `test_more_than_10_postings_refused` (the refusal; the top-10 split itself is shown by the record, not a test) | 10 proposed, 28 queued ([claim C-02]) |
| G5 | Board coverage and fetch age | all four boards complete; fetch at most 2 h old | `blockers` | T4, `test_fetch_older_than_2h_defers` | all four complete; approval 5 min 37 s after the fetch ([claim C-04]) |
| G6 | Independent verification | a checker that imports nothing from the agent re-fetches the boards, recomputes the fingerprint, and must be at most 1 h old; missing posting → REFUSE, unknown → DEFER | [`js3_liveness.py`](../scripts/js3_liveness.py) `check_proposal`; `verification_blockers` | T3 (both), `test_verification_older_than_1h_defers`, `test_no_verification_defers`, `test_checker_*` | 10/10 listed ([claim C-03]); stale posting caught in the isolated failure ([claim C-10]) |
| G7 | Fingerprint binding | SHA-256 of the proposal content; any material change means a new fingerprint and the old approval no longer counts | `fingerprint`, `status` | T9 (both), T10 | the checker's recomputed fingerprint matched ([claim C-03]) |
| G8 | Human approval | only the owner, only at a real terminal, retyping the first 8 fingerprint characters | `_interactive`, `cmd_approve` | T1 (both), T2 (both) | **cleared by Shubham Bagwe** at 21:23:08 UTC ([claim C-04]) |
| G9 | Expiry, supersede, revoke | approval ends after 24 h, when a newer proposal exists, or on `revoke` | `status`, `newer_proposal` | `test_approval_expires_after_24_hours`, `test_newer_proposal_supersedes`, `test_revoke_ends_approval` | approval valid until 2026-12-14 21:23:08 UTC ([claim C-04]) |
| G10 | Decision log | append-only, each line holds the SHA-256 of the previous one; owner records keep the tty, not the OS login | `append_decision` | `test_decision_log_is_hash_chained`, `test_owner_records_carry_no_os_login` | 3 human records, chain intact ([claim C-05]) |

## Who cleared which gate

- **G1–G7, G9, G10:** cleared by code, with records in [evidence.md](evidence.md). The checker for G6 is the independent check.
- **G8:** cleared only by Shubham Bagwe. No agent, test or Claude session can create an APPROVE record without a terminal (T1).
- **Recovery decisions** in both controlled failures: Shubham Bagwe, `decide refuse` ([premortem.md](premortem.md)).

## Known weaknesses (found while building and running, not fixed during the run)

1. **Queued postings don't affect the checker's outcome.** In the pre-registered failure, the checker found the planted posting missing, but because it sat in the NOT REVIEWED queue the outcome stayed `ok` and approval of the other 10 was allowed ([claim C-08]).
2. **`status` does not show per-posting refusals.** After the owner's `decide refuse --key`, `status` on that proposal still reports only the proposal-level state; the refusal is in the log ([`decisions.jsonl`](../data/js5/decisions.jsonl)).
3. **An empty approval reason is accepted.** The owner typed a reason; the code would have recorded `""`.
4. **C4 is disclosed, not gated**, so the §5.5 hard negative was proposed and approved ([artifact.md](artifact.md), [claim C-06]).
5. **The terminal check is friction, not authentication** ([APPROVAL.md §2.3](../APPROVAL.md#23-terminal-confirmation-is-friction-not-authentication)): anything that can fake a pseudo-terminal could approve.
