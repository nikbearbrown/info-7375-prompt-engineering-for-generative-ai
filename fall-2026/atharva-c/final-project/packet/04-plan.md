# 04 · Plan

*Drafted by Claude. Each edge names the evidence that the step before it finished.*

```
data slices + catalogue (committed, 1cb811f)
   │  evidence: sha256 in data/DATA.md; catalogue in git before any suite
   ▼
sf.loop ──► out/<run>/{trace.jsonl, state.json, report.json}
   │  evidence: report.json "exit" ∈ {complete, plateau, budget-exhausted}; error/paused → STOP (no proposal)
   ▼
sf.propose ──► proposal.json (+ fingerprint), proposal.md
   │  evidence: fingerprint recomputes; refuses on an empty suite or a failed run
   ▼
sf.approve (a person) ──► approvals/approvals.jsonl
   │  evidence: row with this fingerprint; reject/defer → STOP
   ▼
sf.export ──► dbt_project/tests/sf_*.sql, APPROVED.json      (refuses unless E1–E6)
   │  evidence: out/export-log.jsonl "EXPORTED"
   ▼
sf.evaluate ──► out/<run>/eval/report.md
   │  evidence: the 3 cells + noise list
   ├── acceptable → done (dbt build optional)
   └── not acceptable → sf.revise (a person decides) → new run folder → propose → approve → export
                         → sf.evaluate --reserve (ONCE) → report that number
```

## Steps and dependencies

| Step | Needs | Produces | Stop / refusal path |
| :--- | :--- | :--- | :--- |
| loop | dev slice, dev faults, budget | suite, scorecard, trace | `paused`, `error` (≥ `max_invalid` invalid specs, or a proposer failure), `plateau`, `budget-exhausted` |
| propose | a run that did not end `error`/`paused`, and a non-empty suite | proposal + fingerprint | "no proposal" (exit 3) |
| approve | proposal whose stored fingerprint recomputes | an approval row | refuses an edited proposal; wrong prefix → nothing recorded |
| export | approval + E1–E6 | dbt tests | REFUSED, naming every failed check (exit 12) |
| evaluate | proposal | report | refuses a second reserve read |
| revise | a person's `--by` and `--why` | new run folder, `revision.json` | rejects invalid edited specs |
| MCP (optional) | an MCP client | dev-only scores, examples, a proposal under `out/mcp-<name>/` | `{"error": ...}` on bad input; no approve or export tool, so a proposal still goes to the human gate |

## State and memory

The loop keeps its state in `out/<run>/state.json` (suite, scorecard, rejected list, counters), rewritten after every iteration. It does not carry memory across runs, and it does not need to: each run starts from the committed data and catalogue, so two runs with the same proposer are comparable. What persists across runs is the human record: `approvals/approvals.jsonl`, `out/export-log.jsonl`, `out/reserve-ledger.jsonl` and `dbt_project/APPROVED.json`. A `replay` run reuses a saved claude run's replies, which is the only cross-run memory.
