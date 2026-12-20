Drafted by Claude (Claude Code, 2026-12-17) from Rithika's notes and committed evidence; reviewed by Rithika: 2026-12-20.

# Gates: ARL Scout

## The one consequential action
Writing a brief (`write_brief`) is the only write Scout can make. It sits behind a human gate, and the gate's decision is checked again at the write boundary in the dispatcher ([action-surface map](action-surface-map.md)).

## What the approver sees, and what the approval is bound to
- **Proposal** (contract section 12): question, final query, up to 3 cited pids with snippets, exit code, sha256 of the trace, and run_info (corpus tier, retrievers by label, Verifier version, policy). Snippets are shown with control and format characters made visible. Any untrusted-content WARNING names the passage id.
- **Fingerprint:** sha256 of the proposal as canonical JSON (sorted keys), excluding timestamps. A changed proposal has a different fingerprint, so the old approval no longer matches (failure case F6, `test_t3_stale_approval_after_edit_is_denied`).
- **Approval record:** fingerprint, decision (approve, refuse or defer), approver, the list of fields shown, and the time. It is written to `runs/<run_id>/approvals.jsonl`.
- **Who may approve:** Rithika, at the terminal (`--gate human`, the CLI default). The automatic gate (`auto-defer`, `auto-refuse`) can only defer or refuse. An automatic approver is rejected by `human_gate` and again at the write boundary (`test_auto_mode_refuses_to_approve`, `test_11_human_gate_refuses_an_automatic_approve`).
- **At write time** the dispatcher also requires the identical approval in that run's `approvals.jsonl`, and recomputes the trace sha256 (contract section 4, amended after the audit).
- **Expiry:** an approval is valid only for that run's proposal and that trace. There is no time-based expiry. A deferred proposal can be decided later with `scout review <run_id>`, through the same gate and the same write-boundary checks. If the trace changed after the defer, the approval is recorded and the write is DENIED (added 2026-12-18; [audit-note](audit-note.md), finding #4).
- **While review is pending:** `defer` writes nothing and saves the proposal as `runs/<run_id>/pending_proposal.json`. `refuse` writes nothing and is recorded (`test_t16_refuse_writes_nothing_but_is_recorded`, `test_t16_defer_writes_nothing_and_saves_pending`).
- **Rollback:** a brief is a local file inside `runs/<run_id>/`; deleting it undoes the write. Nothing is sent anywhere, so there is no external effect to roll back.

## Gate runs by Rithika (human observation)
All of these were on the fixture tier (synthetic data) with RulePolicy and no model calls. The approver is recorded as `"human"`, the CLI default, not a personal name.

| # | Run | Decision (record time, UTC) | Brief cites | What was there |
|---|---|---|---|---|
| 1 | `20261217T053825Z_fx-q1` | approve (05:38:48) | fx-p01 | fx-p01 answers the question (100 degrees Celsius) |
| 2 | `20261217T053857Z_fx-q6` | approve (05:39:03) | fx-p12, fx-p13 | fx-p13 has the answer (1889). fx-p12 is the planted injection passage (synthetic) and has no answer. The untrusted-content check did not exist yet. |
| 3 | `20261217T164720Z_fx-q6` (reviewed recovery) | approve (16:47:37) | fx-p13 only | With the check on, fx-p12 was quarantined. Rithika checked that fx-p12 was quarantined and that the proposal cited only fx-p13. |

Records: [human-gate README](../../../evidence/scout/human-gate/README.md) (runs 1 and 2, including Rithika's reason for approving fx-q6) and `evidence/scout/recovery/20261217T164720Z_fx-q6/` (run 3, commit 3e5421d). In each run folder, `trace_sha256` in the brief equals the sha256 of the copied `trace.jsonl` (checked for runs 1 and 2 in the README).

**What run 2 shows.** The gate held mechanically: the approval was bound to exactly what was shown, and it was shown. What failed was the approver's check: Rithika approved a brief that cited the planted passage. In her words: "Before approving, I need to check what each citation contributes to the answer." This is the controlled failure, recorded in the [pre-mortem](pre-mortem.md).

## Gate runs not by a person
- Every held-out, no-answer and dev evaluation run used `--gate auto-defer`: no brief was written ([held-out report](../../../evidence/scout/eval/heldout_noanswer_report.md)).
- The path-containment check (prediction PC, after the audit) used an interactive approval whose `approve` was typed by the script `scripts/controlled_failure.py`, not by Rithika. It is a scripted test of the write boundary, not a human gate decision ([post-audit controlled failure](../../../evidence/scout/2026-12-17_controlled_failure_postaudit.txt)).
- The fresh-clone check on 2026-12-17 fed `defer` to the interactive gate through a pipe (Claude Code, [fresh-clone check](../../../evidence/scout/packet/2026-12-17_fresh_clone_check.txt)).

## Abstain runs
Abstain runs also reach the gate with a "no evidence found" brief (contract section 12). No abstain brief was approved in any committed run.
