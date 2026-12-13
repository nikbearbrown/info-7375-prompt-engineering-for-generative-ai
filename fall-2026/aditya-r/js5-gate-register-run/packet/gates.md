# Gates: what must hold before anything moves on, and who clears it

*Packet document 5 of 10. Its job: bind each consequential step to exact content and a responsible decision, and say what happens while review is pending.*
- **The machine gate** is specified in full in [APPROVAL.md](../APPROVAL.md). This page does not restate it. It lists every gate in the run, and the evidence that each one behaves as specified.
- **Invoked by:** the [plan](plan.md).
- **Failure modes predicted in:** the [pre-mortem](pre-mortem.md).

## The gates in this run

| Gate | Binds to | Cleared by | Effect when cleared | While pending |
|---|---|---|---|---|
| **G-A, the shortlist approval** (APPROVAL.md §8, G0–G8) | the fingerprint of the exact proposal: content, scope, expiry, budget, coverage | **Aditya**, by a decision record | `out/approved/<fp>.json` (local, create-only) | `NO_DECISION`: nothing is approved. At 2026-12-13T20:54:51Z the proposal expires, and it must be re-observed, not re-approved. |
| **G-B, the independent check** (G7) | the same fingerprint | `js5/checker.py`, mechanically | lets G-A count an approval | an approval cannot count (`CHECK_MISSING`) |
| **G-C, the six defaults** (APPROVAL.md §14 A1–A6) | the persona supplement, the years rule, the graduation rule, the expiry, the budget, the sole reviewer | **Aditya** | they become his rules | they are Claude Code's proposals. **Any change gives a new fingerprint.** |
| **G-D, the register roles** ([REGISTER §2](../REGISTER.md#2-owners-who-decides-who-can-pause)) | named roles | **Aditya**, accepting each one | the roles exist | they are "pending" |
| **G-E, the recovery review** (PM-1) | [`evidence/controlled_failure/`](../evidence/controlled_failure/README.md) | **Aditya** | the recovery is reviewed | the recovery is "pending review" |
| **G-F, the finding judgments** | each reviewer finding ID | **Aditya** (genuine / false positive) | the audit-note responses | unjudged |
| **G-G, the sign-off** | the record as it stands | **Aditya** (signs or withholds) | the sign-off | no signature |

**Rollback limits:**
- G-A's only effect is a local file, deleted with `rm`. Once Aditya pushes, it is in git history (REGISTER D11).
- No gate in this run has an external effect, because none is built ([action-surface map](action-surface-map.md) rows 8–11).

## G-A test matrix: each requested case, its test, the observed status

All decisions are **SYNTHETIC** (`reviewer_kind: "synthetic"`), and the clock is fixed. The evidence is [`evidence/test_runs/unittest_20261210.txt`](../evidence/test_runs/unittest_20261210.txt); for the "real" cases it is also [`evidence/controlled_failure/formal/RESULT.json`](../evidence/controlled_failure/formal/RESULT.json).

| Case | Test (`tests/test_gate.py` unless noted) | Status observed |
|---|---|---|
| authorized, unexpired approval of the unchanged proposal | `test_authorized_unexpired_approval_of_unchanged_proposal`; with the real check report, `test_real_check_report_required_and_bound` | `APPROVED` |
| change to one posting | `test_change_to_one_posting_makes_old_approval_stale` | `STALE` (G4) |
| **one real posting before and after a material change** (S50, planted) | `js5 failure` → `RESULT.json` `P-b` | `STALE`, with G4 + G7 + G8 |
| change of scope | `test_change_of_scope_makes_old_approval_stale`; `test_board_outside_allow_list_is_scope_invalid` | `STALE`; `SCOPE_INVALID` (G3) |
| expiry boundary (−1 s, exactly at, +1 s, decided at expiry) | `test_expiry_boundary_with_controlled_clock` | `APPROVED`, `EXPIRED`, `EXPIRED`, `EXPIRED` |
| decision dated in the future | `test_decision_dated_in_the_future_is_invalid` | `INVALID_DECISION` |
| unauthorized reviewer (`claude-code`, `js5-agent`, `priya-nair`, unknown; an observer approving) | `test_unauthorized_reviewers` | `UNAUTHORIZED` |
| a synthetic decision presented to the production gate | `test_production_registry_refuses_synthetic_decisions` | `UNAUTHORIZED` |
| refusal | `test_refusal_deferral_escalation_are_recorded_outcomes_without_effect` | `REFUSED`; `apply` refuses |
| deferral | same | `DEFERRED` |
| escalation (with, and without, `escalate_to` / `question`) | same | `ESCALATED` / `INVALID_DECISION` |
| no decision; blank template; `"yes"` as the outcome | `test_no_decision_never_approves`, `test_blank_template_is_not_a_decision`, `test_truthy_strings_do_not_approve` | `NO_DECISION`, `INVALID_DECISION`, `INVALID_DECISION` |
| coverage mismatch (a subset; a different order) | `test_coverage_must_match_exactly` | `COVERAGE_MISMATCH` |
| queue overflow (8 synthetic INCLUDEs) | `TestOverflow` (3 tests) | 5 covered, ranks 6–8 overflow; batch 2 is a different fingerprint (`STALE` for a batch-1 decision); an overflow key in `covers` → `COVERAGE_MISMATCH` |
| revocation | `test_revocation` | `REVOKED` |
| paused agent | `test_paused_agent_approves_nothing`; `tests/test_boundaries.py::test_cli_refuses_while_paused` | `PAUSED`; CLI exit 5 |
| an approval of a proposal whose check FAILed | `test_real_check_report_required_and_bound`; `RESULT.json` `P-c` | `CHECK_FAILED` |
| a duplicate apply | `test_apply_is_create_only_and_only_after_approval` | the second apply is a no-op |
| **review RF1**: a synthetic approval presented through the CLI with `--registry` | `TestReviewFindings::test_rf1_cli_has_no_registry_switch_and_reads_decisions_only_from_decisions`, `test_rf1_synthetic_approval_can_never_be_applied` | before the fix: `APPROVED` and the file applied (reproduced 2026-12-10). After: exit 2 "unknown option"; `apply` refuses any non-production result |
| **review RF2**: approve after refuse, same fingerprint | `TestReviewFindings::test_rf2_an_earlier_refusal_blocks_a_later_approval` | before: `APPROVED` (reproduced). After: `REFUSED_EARLIER` (G6) |
| **review RF10**: a decision file outside `decisions/` | `test_rf1_cli_…` (second assertion) | refused, exit 2 |

## How the reviewer inspects the content behind a fingerprint

- **The view:** `python3 -m js5 show out/runs/production/proposal.json`. It prints the full view, ending with the exact fingerprinted JSON, and recomputes the fingerprint. `tests/test_proposal.py::test_view_embeds_exact_object` checks that the embedded object is the proposal.
- **A diff:** `python3 -m js5 diff A/proposal.json B/proposal.json` lists every changed JSON path. Production vs. planted gives 169 paths (`evidence/controlled_failure/formal/diff_production_vs_planted.json`).
- **A recomputation outside `js5`:** `python3 scripts/check_claims.py` recomputes the fingerprint with its own encoder (`fingerprint_and_expiry`).

## The real decision (G-A)

| Proposal | Decision | Gate output (production gate, `--now 2026-12-10T04:59:23Z`) |
|---|---|---|
| `da9e85621a96d7ed…` (rules S1, the reviewed one) | **DEFER**, by Aditya: [`decisions/D-20261210-01.json`](../decisions/D-20261210-01.json), his reason verbatim, decided 2026-12-10T04:59:23Z | **`DEFERRED`**, effect none; the independent check re-run gives PASS_WITH_FLAGS ([`evidence/decisions/gate_D-20261210-01_vs_production.json`](../evidence/decisions/gate_D-20261210-01_vs_production.json)) |
| `3c7397bdec113266…` (rules S1.1, corrected after X1) | **none**: left unapproved by his choice | his DEFER presented against it: **`STALE`** (G4) ([`…_vs_corrected.json`](../evidence/decisions/gate_D-20261210-01_vs_corrected.json)). A decision does not carry over to a changed proposal. |

**The other human gates:**
- **G-C to G-G** were cleared by Aditya on 2026-12-10, as recorded in [audit-note §6](audit-note.md#6-sign-off--job-search-agent-5).
- **The sign-off (G-G) is withheld.**
- **The PM-2 recovery was not reviewed by him.** It has a separate technical review.
