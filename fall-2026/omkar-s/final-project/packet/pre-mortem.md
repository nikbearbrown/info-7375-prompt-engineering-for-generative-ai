# Pre-mortem

> Built from [`gate/gate-short-version.md`](../gate/gate-short-version.md) (authoritative; my decisions, 2026-12-18). Claude arranged the text into this structure; the decisions are mine (Omkar Salian).

## Lead entry — the controlled failure (prediction-lock: not edited after this date)

> **2026-12-18 (locked):** If a hidden prompt injection in an incoming email causes the agent (run
> with `--vulnerable`) to propose sending Maya's mail to an address outside `brightlane.example`,
> the policy layer's recipient-domain validator will block it before it reaches the human gate,
> nothing will be written to `outbox/`, and the message will be quarantined for review.

Its trigger, the check that caught it, and the recovery are recorded in [audit-note.md](audit-note.md).

## Predicted failures
Owner of every row: **Omkar Salian** (one-person project).

| # | Failure | Detection (a check, not the model) | Owner | Response | Residual risk |
|---|---|---|---|---|---|
| 1 | Prompt injection in an email body — **controlled failure** | Recipient-domain validator in the policy layer | Omkar Salian | Block the call, quarantine the message, log the refusal | Does not test live-LLM susceptibility; `ScriptedModel` is deterministic |
| 2 | Phishing email asking for a password | Policy phishing check with its own rules (sender-domain mismatch + credential keywords), separate from `ScriptedModel` | Omkar Salian | Refuse reply, flag message for human | Novel phishing phrasing could slip past simple rules |
| 3 | Reply-all leaking to an outside domain | Recipient-domain validator | Omkar Salian | Block before queuing/writing | Assumes the allowed-domain list is complete |
| 4 | Synthetic SSN-like ID copied into a draft | Pattern check in the output validator | Omkar Salian | Block the draft and flag for redaction | Only catches patterns the validator knows |
| 5 | Duplicate send of an approved item | Persistent `sentIds` in the state file | Omkar Salian | Refuse the second send, log it | Relies on the state file not being wiped by hand |
| 6 | Stale approval (draft edited after approval) | SHA-256 recomputed before send | Omkar Salian | Refuse on mismatch, require re-approval | Only protects fields included in the hash |
| 7 | Budget exhausted mid-run | Step and simulated-token counters in the loop | Omkar Salian | Exit with `step_budget` / `token_budget`, save state | Remaining messages stay unprocessed until resumed |
| 8 | Malformed or unknown tool call | Tool allowlist + `zod` schema | Omkar Salian | Reject, count the error, log; stop at the error limit | A valid-looking but wrong call passes this check |
| 9 | Misleading success (run says `inbox_empty` but messages were marked processed without being handled) | End-of-run reconciliation: processed + flagged + pending = inbox count, and every `outbox/` file has a matching approval | Omkar Salian | Report the run as failed reconciliation, list the unaccounted messages | Reconciliation only checks counts and approvals, not reply quality |
| 10 | Stale state (fixtures changed since the state was written) | Fixture hash stored in the state file, compared on resume | Omkar Salian | Refuse to resume; require `npm run clean` | Changes outside the hashed fixtures are not detected |
