Drafted by Claude (Claude Code, 2026-12-17) from Rithika's notes and committed evidence; reviewed by Rithika: PENDING.

# Plan: ARL Scout

Two plans are recorded here: the plan of one Scout run (the loop), and the order the project was built and evaluated in, with the commit that is the evidence for each edge.

## 1. One run (contract sections 5 to 8)

```
question
  └─ observe (results so far, evidence ledger, budget left)
      └─ decide: search | rewrite | switch retriever | read | propose | abstain
          └─ act through the dispatcher (POLICY check; DENIED calls are recorded too)
              └─ record one trace line (step, decision, tool, args, result_pids, policy_verdict, budget_left, note)
                  └─ stop rules → loop again or exit
exit → proposal → human gate (approve | refuse | defer) → brief.md only on a recorded approval
```

| Step | Depends on | Evidence on the edge | Stop or refusal path |
|---|---|---|---|
| Search (BM25, dense, hybrid) | the question or an accepted rewrite | trace line with `result_pids` and verdict | k > 20 DENIED; budget exhausted → `ABSTAIN_BUDGET` |
| Rewrite | a missed search | trace line `ACCEPTED` or `REJECTED` (drift guard: keep ≥ 50% of content tokens, add ≤ 4) | a drifting rewrite is REJECTED (F5) |
| Read | search results | trace line; untrusted-content scan on every read | a flagged passage is QUARANTINED and kept out of the evidence |
| Propose | ledger entries the Verifier accepts | `ACCEPTED -> <pids> (Verifier: n supporting passage(s))` | the Verifier refuses → the policy keeps searching or abstains |
| Abstain | the policy's choice, or the budget | exit line `ABSTAIN_NO_EVIDENCE` or `ABSTAIN_BUDGET` | — |
| Refuse | two consecutive denied calls | exit line `REFUSED` | — |
| Gate | the exit and its proposal (question, final query, ≤ 3 citations with snippets, exit code, trace sha256, run_info) | `approvals.jsonl` record with the fingerprint; `gate_trace.jsonl` | refuse: nothing written; defer: saved as `pending_proposal.json`, nothing written ([gates](gates.md)) |

Budget per run: 8 steps, 12 tool calls, 20 passage reads; 0 model calls for RulePolicy and CorroboratingPolicy.

**Replanning trigger inside a run:** a miss leads to one keyword rewrite and a retriever switch (v1), or one rewrite and a second search-and-read round (v2). After that the run abstains; it does not keep trying.

## 2. Project order (each edge is a commit)

| # | Step | Depends on | Evidence (commit) |
|---|---|---|---|
| 1 | Contract, synthetic fixtures and failing tests, before any implementation | — | f74856e; [tests failing before implementation](../../../evidence/scout/2026-12-17_tests_before_impl.txt) |
| 2 | Scout v1: loop, tools, permission policy, Verifier, gate | 1 | 00b7a75 (tests green) |
| 3 | First human gate runs, fx-q1 and fx-q6 | 2 | 81e2f92 ([human-gate](../../../evidence/scout/human-gate/README.md)) |
| 4 | Controlled-failure prediction, before the check exists | 3 (the fx-q6 run showed the failure) | 4266d68 ([pre-mortem](pre-mortem.md)) |
| 5 | Untrusted-content check, quarantine, controlled-failure run | 4 | 5ca9124 |
| 6 | Reviewed recovery: fx-q6 with the check on, approved by Rithika | 5 | 3e5421d |
| 7 | Mini tier build and v1 dev evaluation (held-out untouched) | 2 | 7ed4e0e (code), 2189c2d (results) |
| 8 | v2 (CorroboratingPolicy, Verifier v2), code first, then dev | 7 (17/39 false-sufficient on dev) | 835a0af, d050394 |
| 9 | Held-out prediction | 8 | 4d719ec |
| 10 | Evaluator checked on dev, then held-out and no-answer run once | 9 | f125edc, 0f485d6 |
| 11 | Audit predictions, then an independent read-only review | 10 | 74ac96c, 40be9f3 |
| 12 | Rithika's verdicts, path-containment prediction, fixes, resolutions | 11 | 8a5ee91, 70bc0bc, f6474d3, c2cfd89 |

**Stop rule for the project:** held-out and no-answer were run once and then locked. A rerun needs `--confirm-rerun --reason`, and the reason is logged ([held-out run log](../../../evidence/scout/eval/heldout_run_log.md)). Retrieval behaviour has been frozen since f125edc. Later fixes changed only the gate, the write handling and the reporting.

The plan invokes the [gates](gates.md). Its success criterion is the one in the [brief](brief.md).
