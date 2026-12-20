# 04 · Plan

**Previous:** [03 action-surface](03-action-surface.md) · **Next:** [05 gates](05-gates.md)

Steps in the order they happened, each with the evidence on its edge. Hashes are commits in this folder's history.

| # | Step | Depends on | Evidence on the edge |
|---|---|---|---|
| 1 | Design decisions 1–9 and premortem | — | [DECISIONS.md](../DECISIONS.md), `0e089c44` |
| 2 | Contract + 54 tests, all failing on stubs | 1 | [CONTRACT.md](../CONTRACT.md), [evidence/00](../evidence/00-tests-before-implementation.txt), `2b73bd9d` |
| 3 | Core implementation, 54/54, tests unchanged | 2 | [evidence/01](../evidence/01-tests-after-implementation.txt), `5fe0e1cb` |
| 4 | Breakable service, 12 scenarios with a fixed 7 dev / 5 held-out split, incidents + ablated twins | 1 | [scripts/scenarios.py](../scripts/scenarios.py), [evidence/02](../evidence/02-make-incidents.txt); dev-02's key checked by hand |
| 5 | Tools-off probe | 3 | [evidence/03](../evidence/03-tools-off-probe.txt): `NO_TOOLS` |
| 6 | v1 dev run vs baseline; dev-07 judged a genuine failure, prompt kept | 3, 4 | DECISIONS 10–11; results/dev-claude-… and dev-baseline-… |
| 7 | Held-out set 1 predictions, then one run, then the gate | 6 | [PREDICTIONS.md](../PREDICTIONS.md) `28e10a90`; [results](../results/heldout-claude-20261215T160742Z/report.md); 5 decisions `3060d7cc` |
| 8 | Controlled failures A, B, C | 3 | [evidence/05](../evidence/05-controlled-failure-tamper.txt), [04](../evidence/04-controlled-failure-budget.txt), [06](../evidence/06-controlled-failure-contract.txt) |
| 9 | MCP feasibility probe | 3 | [evidence/07](../evidence/07-mcp-probe.txt), `02fab82e` |
| 10 | v2 decisions 12–19; held-out set 2 generated before any v2 code, unopened | 9 | DECISIONS 12–19, [evidence/08](../evidence/08-make-heldout-set2.txt), `770ffed6` |
| 11 | CONTRACT_V2 + 50 tests failing on stubs; my own test | 10 | [CONTRACT_V2.md](../CONTRACT_V2.md), [evidence/09](../evidence/09-v2-tests-before-implementation.txt) `4838805c`; [tests/test_pavan.py](../tests/test_pavan.py) `5732ad75` |
| 12 | v2 implementation, 114/114, tests unchanged | 11 | [evidence/10](../evidence/10-v2-tests-after-implementation.txt), `ca0043a5` |
| 13 | v2 dev run | 12 | [evidence/11](../evidence/11-v2-dev-run.txt): 21/21 |
| 14 | Held-out set 2 predictions, then one run each of baseline, frozen v1 and v2, then the gate | 13 | PREDICTIONS.md `e53315af`; [evidence/12](../evidence/12-heldout2-baseline.txt), [13](../evidence/13-heldout2-v1.txt), [14](../evidence/14-heldout2-v2.txt); 5 decisions `fee20d03` |
| 15 | Controlled failure D (the premortem): prediction, trigger, catch, gate, recovery, gate | 12 | PREDICTIONS.md `30f6c5ab`; [evidence/15](../evidence/15-controlled-failure-premortem-trigger.txt), [16](../evidence/16-controlled-failure-premortem-recovery.txt); `e60316e5` |

## Stop paths (in code)
- `completed`: every incident ran its 3 runs.
- `budget_calls` / `budget_time`: checked **before every** model call; proven live in controlled failure B.
- A broken answer gets **one** retry, then the run is marked `contract_broken` and goes to the gate (controlled failure C).
- v2: the 11th tool call is refused, and `--max-turns 15` bounds a conversation.

## Refusal paths
- The model may refuse to diagnose: `insufficient_evidence` with no lines. That always goes to a person.
- The gate refuses to record a decision on a card that changed after it was shown (controlled failure A).
- The MCP server refuses bad incident ids, bad ranges, invalid patterns, calls past the cap, and a seen file
  outside `results/` ([tests/test_tools_v2.py](../tests/test_tools_v2.py), [tests/test_mcp_server.py](../tests/test_mcp_server.py)).
