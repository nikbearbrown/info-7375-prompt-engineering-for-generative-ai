# Action-surface map — WorthLoop

**Date:** 2026-12-18

[Data boundary](data-boundary.md) → Action-surface map → [Plan](plan.md)

## Who has authority?

Prasad defines the rules and gives or withholds a typed CLI approval.
The operator starts and can interrupt a local run. Claude Code may
build at the student's direction; Claude's judgment and MCP requests
carry no approval authority. An employer or reviewer is not contacted
by the agent.

| Surface | Reads | Writes or sends | Authority and restriction |
|---|---|---|---|
| Watch loop, `python3 -B -m agent` | Local config, persona, state, permitted evidence; public API responses | HTTPS read requests to the two exact allowed hosts; state, evidence, output; append notes; create proposals | GATE.md §2 and §5; per-call policy through the tool layer; no external submission |
| Exceptional agent write | Named local path | One explicitly allowed write | Typed `--approve <exact path>` for that run; code limits approval-only files to config.json and CONTRACT.md; cannot override never-write paths |
| Packet command | Existing proposal, claim values, persona | Create a packet under `packets/` | Separate operator-invoked tool; no approval, send or outbox write |
| Approval command | Exact proposal/packet, claims, persona, scope and existing approval record | Append approval events; create exact approved copy for a valid yes | Human types full SHA-256, name and necessary acknowledgements/readings; may refuse, defer, escalate or withdraw |
| Handoff command | Packet, approval, saved approved copy and predicate inputs | Create byte-identical local outbox copy only if approval counts; append receipt even when held | Explicit operator command; re-evaluates gate; no transmission |
| MCP `score_posting` | Allowed frozen corpus; sealed-list exclusion | Return score over stdio | Read-only business action; no approval |
| MCP `check_approval`, `list_proposals` | Proposal files and gate status | Return status over stdio | No append to approvals.tsv or approved copies |
| MCP `request_shortlist` | An existing proposal and its fingerprint | Create one request file; return result | Request only; cap of 100 tool calls for the session; cannot approve or hand off |
| MCP server | Its own session | Local transcript | Transcript is evidence, not approval |
| Evaluation tools and external judge | Frozen corpus, prompts, saved replies and permitted evaluation data | Evaluation reports/replies when explicitly invoked; offline rebuild compares without rewriting | Operator-controlled, limited sealed-data exception; no model call inside the agent loop |
| Verifier | Project files, sibling corpus when available | Temporary test copy only; does not write into the project tree | Offline operator command; reports actual failures and skips |
| Publication or external delivery | Files a human chooses | GitHub, Canvas, demo upload or any future use | Separate human action outside WorthLoop; no application/email sent by the prototype |

## Never

The agent may not apply, email, message, log in, submit a form,
spend money, use credentials, delete files, follow redirects beyond
the allow-list, change budgets or edit GATE.md. The agent and MCP
server may not authorize a packet or write its approval or outbox
records. An approval flag is not permission to bypass a never-write
rule.

The two allowed network hosts are `boards-api.greenhouse.io` and
`api.ashbyhq.com`, using HTTPS with exact host matching. Network
requests here are reads of public job-board data, not submissions.

## Enforcement and evidence

The authority boundary is implemented at
[agent/policy.py](../agent/policy.py) and
[agent/tool_layer.py](../agent/tool_layer.py), not just in a prompt.
The detailed rules are [GATE.md](../GATE.md) §5 and
[FINAL_CONTRACT.md](../FINAL_CONTRACT.md) §2–§3.

The [Build 2 report](../review/build2_mcp_gate_report_2026-12-14.md)
and [scripted transcript](../transcripts/mcp_server_2026-12-14T175940Z.jsonl)
show the MCP interface and boundary tests. They do not establish a
live Claude-client session.

A human must still judge whether a claim is a fair interpretation of
its field. Enforcing file permissions and checking a quoted value
does not establish semantic truth. This distinction governs the
[plan](plan.md) and [gates](gates.md).
