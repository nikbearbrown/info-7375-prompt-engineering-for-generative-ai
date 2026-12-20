# 5. Gates

prev: [plan](plan.md) · next: [premortem](premortem.md)

## G1: the human gate on every report

**What the approver sees:** the full rendered report from `python3 -m optc.gate show <proposal> --by "Saloni M"`.
It includes every posting grouped by decision, the reason code, API status and date, H-1B numbers, the
refusal phrase quoted, years asked, slack, the FRAGILE alternatives, the URL, and the KNOWN LIMITS line.

**What binds the decision to that view:** the fingerprint is the SHA-256 of that exact text.

| condition | rule | test |
|---|---|---|
| A1 | approver is listed in `config/gate.json` (only "Saloni M") | `test_A1_unknown_approver_refused` |
| A2 | `--reviewed` (≥ 12 hex) is a prefix of the fingerprint of the report **re-rendered at decision time** | `test_A2_review_of_a_changed_report_does_not_count` |
| A3 | that same fingerprint was `show`n to that same person | `test_A3_decide_without_show_refused` |
| A4 | proposal is at most 24 h old | `test_A4_expired_proposal_refused` |
| A5 | approve only: the independent check finds nothing | `test_A5_independent_check_blocks_unsafe_approval` |
| A6 | approve only: every recommended item's evidence is ≤ 2 days old | `optc/gate.py` (no separate test) |
| A7 | refuse and defer need a reason | `test_A7_refuse_needs_reason` |
| E1 | export re-verifies A2, A4 and A5, then re-checks each recommended posting with **both** liveness sources (the API, and since the review fix the page check) and drops any that fail | `gate.export` (no separate test) |

**Choices:** approve, refuse or defer. Every decision is appended to `out/decisions.jsonl` with the
fingerprint, so a reader can show what was approved and when.

**What the gate does not bind:** whether I actually opened each URL. The fingerprint proves which text
was shown, not that I read it. My real decisions and my reasons are in [evidence §5](evidence.md#5-live-run-and-gate).

## G2: the held-out gate

`python3 -m optc.evaluate --set heldout` refuses unless `config/rules.json` is committed and unchanged.
It refuses a second run unless I record why (`--again`). The ledger is `out/eval/heldout-ledger.jsonl`. **Limit:**
`rm -rf out/` would delete it, so the guard is only as strong as the owner. The tamper-evident record is the copy
committed in `evidence/raw/heldout-ledger.jsonl` (commit `82007581`), which shows one run.

## G3: prediction gates

- `scripts/controlled_failure.py trigger` refuses until my prediction in
  [CONTROLLED-FAILURE.md §1](../CONTROLLED-FAILURE.md#1-my-prediction-written-and-committed-before-the-trigger) is committed.
- `scripts/review_packet.py` refuses until my predictions in [audit-note §1](audit-note.md#1-my-predictions-before-the-critique) are committed.

## Who may change the gates

Only me. The agent cannot write `config/` (`test_write_to_config_refused`).
