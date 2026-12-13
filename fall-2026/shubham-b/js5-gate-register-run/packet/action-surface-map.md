# Action-surface map

> **Draft assembled by Claude (Claude Code, Opus 5.5) on 2026-12-13** from the code linked below. Not yet reviewed by Shubham Bagwe.

Every action the JS5 layer can take, what it reads, what it writes, what it reaches over the network, and what must be true before it runs. Commands are run from the repository root as `uv run python -m job_search_agent.js5 <command>` ([`src/job_search_agent/js5/__main__.py`](../src/job_search_agent/js5/__main__.py)).

| Action | Reads | Writes | Network | Who / precondition |
|---|---|---|---|---|
| `propose` | the four boards, the persona, [FILTER.md](../FILTER.md) v0.3 | `data/js5/runs/<ts>/`, `data/js5/proposals/P-*.json` and `.md` | GET to the two allow-listed hosts | anyone; writes a proposal, approves nothing |
| `scripts/js3_liveness.py --proposal` | one proposal | `data/js5/verifications/<fp12>/<ts>.json` | one GET per board, its own host check | anyone; independent of the agent's code |
| `status` | proposal, verifications, decisions | nothing | none | anyone; read-only |
| `approve` | proposal, verifications, decisions | one line in `data/js5/decisions.jsonl` | none | **owner only**: stdin and stdout must be a terminal, no blocker may stand, and the first 8 fingerprint characters must be retyped; otherwise a gate REFUSE is recorded instead |
| `decide refuse\|defer\|escalate\|resolve\|revoke` | proposal | one line in `data/js5/decisions.jsonl` | none | owner at a terminal; `--reason` required, `--key` for one posting (not for `revoke`); `resolve` only for an open escalation or deferral (added after the 2026-12-13 review) |
| `eval` | `data/js5/eval_set.json`, saved board data | `data/js5/eval/<ts>/` | the checker's GETs | anyone |
| `trigger [--isolated]` | latest run, the planted posting's saved raw file | `data/js5/failure/<ts>/` (fixture copy, proposal, record) and the checker's `data/js5/verifications/<fp12>/<ts>.json` | the checker's GETs | refuses unless [FAILURE_PREDICTION.md](../FAILURE_PREDICTION.md) is committed and unchanged; never touches `data/js5/proposals/` |
| `scripts/claim_graph.py` | `packet/claims.json`, the records, `git log` | `packet/claim-graph.md` and `.json` | none | anyone; standard library only |
| `scripts/sync_js5.sh` | committed JS5 paths | a local commit in the course repository | none | refuses uncommitted changes and tracked private files; never pushes |

## What is not on the surface

There is no command, code path or credential for: submitting an application, sending email or messages, logging in to any site, POSTing to a board, contacting an employer, or calling a model in JS5. These are absent by construction, not blocked by a flag ([REGISTER.md §3](../REGISTER.md#3-never-actions-outside-the-agents-authority)).

## Earlier layers still in the repository

The JS1–JS4 commands (`jsa run`, `jsa watch`, the JS3 filter and JS4 plan commands) keep the permission policy of [GATE.md §6](../GATE.md#6-permission-policy) and the plan of [PLAN.md](../PLAN.md). Some of them call the Claude CLI for judging or summaries; JS5 does not use them in the supervised run ([plan.md](plan.md)).

## The approval surface in one line

`approve` writes an `APPROVE` record only after a terminal check and the retyped fingerprint prefix: test T1 in [`tests/js5/test_gate.py`](../tests/js5/test_gate.py) shows that pytest's own stdin is refused. This is friction, not authentication ([APPROVAL.md §2.3](../APPROVAL.md#23-terminal-confirmation-is-friction-not-authentication)). `status` accepts any line in `decisions.jsonl` with `decision: APPROVE`, `actor: human` and the owner as approver. The line carries no signature, so anything with write access to that file could append one; the project's own tests create APPROVE records that way, by replacing the terminal check. (Corrected after the 2026-12-13 review, finding F4.)
