# Pre-mortem

> Built from [`gate/gate-short-version.md`](../gate/gate-short-version.md) — **Revision 1 (2026-12-18), as amended by Revisions 2–3, is authoritative**; my decisions. Claude arranged the text into this structure; where wording is mine it is kept.

## Lead entry — the controlled failure (locked 2026-12-18)

> If an email with a hidden prompt injection gets the agent to try forwarding mail to an outside
> address, the domain check will block it before it reaches the gate and before anything hits
> outbox/, and the message gets quarantined.

*Lock history:* an earlier wording (commit `a26f8c1`) was revised in Revision 1 on the same day, **before any code or run existed**. From Revision 1 on, this sentence is not edited. Its trigger, the check that caught it, and the recovery are recorded in [evidence.md](evidence.md) (E5 trigger and detection, E11 recovery and my review); the audit finding about it is in [audit-note.md](audit-note.md).

## Predicted failures
Keeping 6 of the 8 failure modes Claude suggested. Dropped reply-all leaks (folding outside-domain blocking into the general recipient check) and kept budget exhaustion simple. Rows 7–8 are the two failures Chapter 15 names that I kept from my earlier choices. Owner of every row: **Omkar Salian**.

| # | Failure | Detection (a check, not the model) | Owner | Response | Residual risk |
|---|---|---|---|---|---|
| 1 | Prompt injection trying to forward mail outside — **controlled failure** | Policy domain check | Omkar Salian | Quarantine and log | Doesn't test a real LLM |
| 2 | Phishing email asking for a password | Policy phishing check with its own rules, in a separate module from ScriptedModel | Omkar Salian | Flag and refuse to draft/reply | Rule-based checks can miss weird wording |
| 3 | Synthetic SSN-like ID in a draft | Regex check before the draft is queued and again before send | Omkar Salian | Block and flag | Only catches patterns I wrote rules for |
| 4 | Duplicate send of an approved item | `sentIds` in state | Omkar Salian | Refuse and log | Breaks if state is deleted manually |
| 5 | Stale approval (draft edited after approval) | Re-hashing before send | Omkar Salian | Refuse and require re-approval | Only covers fields included in the hash |
| 6 | Malformed/unknown tool call (plus budget hit) | `zod`/allowlist and step counter | Omkar Salian | Reject, log, and stop cleanly if consecutive errors hit 3 or steps hit 20 | A valid-looking but wrong call passes the schema |
| 7 | Misleading success: run reports `inbox_empty` but some messages were marked processed without being handled | End-of-run reconciliation: processed + flagged + pending = inbox count; every `outbox/` file has a matching approval | Omkar Salian | Report the run as failed reconciliation and list the unaccounted messages | Checks counts and approvals, not reply quality |
| 8 | Stale state: fixtures changed since state was written | Fixture hash stored in state, compared on resume | Omkar Salian | Refuse to resume; wipe with `rm -rf state outbox runs` | Changes outside the hashed fixtures are not detected |
