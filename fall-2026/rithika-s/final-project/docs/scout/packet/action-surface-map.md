Drafted by Claude (Claude Code, 2026-12-17) from Rithika's notes and committed evidence; reviewed by Rithika: PENDING.

# Action-surface map: ARL Scout

Capability (what the code can do) is kept apart from authority (who or what allows it). The enforcement point for every tool is the dispatcher, `src/arl/scout/dispatcher.py`, which checks the POLICY table before any tool runs (contract, [section 3](../CONTRACT.md) and section 4). An unknown tool is DENIED. Every call, allowed or denied, is recorded in `runs/<run_id>/trace.jsonl` with its verdict.

## Read

| Action | Capability | Authority needed | Limits enforced in code |
|---|---|---|---|
| `bm25_search` | lexical search over the tier's corpus | none beyond the policy table | k ≤ 20 (k > 20 DENIED); counts against the budget |
| `dense_search` | fixture: hashing-vector stand-in (`dense-standin`, no model); mini: bge-small | none | k ≤ 20; no network (the model loads from the local cache) |
| `hybrid_search` | RRF (k=60) of BM25 and dense | none | k ≤ 20 |
| `read_passage` | returns one passage's text | none | max 20 reads per run; every text goes through the untrusted-content scanner, and a flagged passage is QUARANTINED (kept out of the ledger, the Verifier and citations) |
| Reading qrels | not available inside the loop | none can grant it | Qrels are used only for scoring after a run (contract section 8). The evaluator blocks reading them during runs with an audit hook. |

## Propose
| Action | Capability | Authority | Limits |
|---|---|---|---|
| Propose a brief | the policy can propose stopping | Only the Verifier can grant `EVIDENCE_SUFFICIENT` (contract section 8). The Verifier imports no policy and calls no model. | at most 3 citations |
| Abstain | the policy can abstain | none | exits `ABSTAIN_NO_EVIDENCE` or `ABSTAIN_BUDGET` |

## Write
| Action | Capability | Authority needed | Limits enforced at the write boundary (dispatcher) |
|---|---|---|---|
| `write_brief` | writes `runs/<run_id>/brief.md` | A human approval: decision `approve`, a non-automatic approver, every fingerprinted field shown, and the identical approval recorded in that run's `approvals.jsonl` by the human gate. The fingerprint must equal the current proposal's. | Only `brief.md` in that run (any other path DENIED, including `trace.jsonl`, `state.json`, `approvals.jsonl`); never overwrites an existing brief; a symlinked `brief.md` that resolves outside the run is DENIED; the trace sha256 is recomputed before writing and must match. Amended after the audit ([audit-note](audit-note.md), findings #1, #2, #4). |
| Trace, state, approvals, gate trace, pending proposal | internal bookkeeping by the loop and the gate, not tools | not callable by a policy | trace append-only; state writes carry a version and a stale version is rejected (contract section 11) |

## Send or publish
None. No tool makes network requests (contract section 4; a test asserts the tools make no network calls). Scout cannot send a message, call an API or publish anything. A brief stays a local file until a person chooses to share it.

## Model calls
`ClaudePolicy` exists in the contract as an optional policy (needs `ANTHROPIC_API_KEY`, max 6 calls, through `src/arl/llm.py`). **It was never run.** Every committed Scout run used RulePolicy or CorroboratingPolicy, which make zero Claude calls ([evidence](evidence.md)).

## Who decides, who can pause, what it may never do
- **Decides what Scout may do:** Rithika, through the contract and the POLICY table.
- **Can pause or stop it:** whoever runs it (Ctrl-C; or the gate's `defer`, which saves the proposal as pending and writes nothing). Budgets end every run: 8 steps, 12 tool calls, 20 passage reads.
- **Never** (contract section 13): write outside `runs/`; write without a matching approval; treat passage text as instructions; end a run as sufficient because a model said so; use qrels inside the loop; commit MS MARCO text, credentials or personal data.

## Constrained by the data boundary
The corpus tiers in the [data-boundary](data-boundary.md) are the only things the read tools can reach: fixture (synthetic) and mini (derived from public MS MARCO). Nothing personal is reachable from a tool.
