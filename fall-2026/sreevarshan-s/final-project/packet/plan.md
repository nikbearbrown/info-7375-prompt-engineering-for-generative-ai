# Plan

How the agent runs: a bounded **observe → decide → act → record → stop** loop ([`agent/loop.py`](../agent/loop.py)), with a human approval gate between the proposal and the one action.

## The loop

Each pass of the loop runs five steps:

1. **Observe.** `Loop.observe()` reads four things: whether a `STOP` file exists, whether the budget is used up (`Budget.exhausted()`), the remaining queue, and the iteration count. Every observation is appended to `output/loop_trace.jsonl`.
2. **Decide.** `Loop.decide()` applies the stop conditions in a fixed order (`STOP`, budget, empty queue, iteration limit). If none applies, it picks the next queued run. The decision is recorded. The decision is never "the model said done": there is no model in the loop.
3. **Act.** It runs one queued item with the tools: `LivenessTool`, `GateRunner`, `FileWriter`, and `agent.supervised_run`.
4. **Record.** The result goes to the trace, and `output/loop_state.json` is rewritten with the runs done, the queue remaining and the budget used.
5. **Stop.** The loop ends with one of `finished`, `incomplete`, `budget_exhausted` or `error`, saved in the state file and as the process exit code (0, 1, 3, 2).

The queue holds at most **3 runs**, one per iteration:

| Run | Mode | Steps | Expected |
|---|---|---|---|
| `real` | production, real UTC clock | liveness (bundled file, or GETs with `--live`) → gate → `proposal.json` if anything is proposed → supervised run (looks for `approvals/<fingerprint>.json`) | Without a signed record: `defer` (no record) or `refused_by_gate`. Nothing written |
| `eval_seeded` | test, SEEDED clock 2026-12-01 | gate on the bundled evidence → TEST approval record → supervised run | `approve`; TEST shortlist in the eval folder |
| `eval_changed` | test, SEEDED clock | the same, but one posting title changed after approval | `refused_by_gate` by Rule 1; nothing written |

## Dependencies and the evidence on each edge

```
inputs/ ──(sha256 per file, inputs/MANIFEST.json)──▶ evidence.load_snapshot
  │   with --live: LivenessTool GETs ──(output/loop/<id>/real/liveness_results.json)──▶
  ▼
gate.run ──(gate summary: counts, reasons; output/loop/<id>/real/summary.json)──▶
  ▼
proposal.json ──(fingerprint = sha256 of canonical content; source hashes; spec_sha256; expires_at)──▶
  ▼  author runs agent.approve: sees every posting and flag, types them, signs
approvals/<fingerprint>.json ──(ssh_signature over the whole record)──▶
  ▼
supervised_run: rules 0–16 ──(audit line in output/audit.jsonl, with every rule's detail)──▶
  ▼  only if all 17 pass
output/approved_shortlist.json ──(entry names its fingerprint)
```

## Stop conditions

| Condition | Status | Where checked |
|---|---|---|
| `STOP` file exists | `incomplete` | Every observation |
| 100 requests made, or 120 s elapsed, or the next request would pass 120 s | `budget_exhausted` | Every observation and before every request (`Budget.spend_request`) |
| Queue empty | `finished` | Every observation |
| 3 iterations done with work left | `incomplete` | Every observation |
| A tool raised an exception | `error` | Around every act |

## Refusal paths

- **The gate** skips, defers or escalates a posting. Only `propose` reaches a proposal, and at most 10 postings are proposed.
- **No proposal** (for example stale evidence): the supervised run records `defer`, "no proposal file".
- **No approval record**: `defer`, "no approval record".
- **The author refuses or defers** in `agent.approve`: the record says so, and nothing is written.
- **Any of rules 0–16 fails**: `refused_by_gate`, with the failing rules listed in the audit line and nothing written.
- **`PAUSE` exists**: `defer`, "paused".
- **The policy refuses** a write or request: `PolicyViolation`, and the loop ends `error`.

## Budgets

| Budget | Limit | Source |
|---|---|---|
| HTTP requests per loop | 100 (`MAX_REQUESTS`) | [`agent/loop.py`](../agent/loop.py) |
| Wall-clock time per loop | 120 s (`TIME_LIMIT_SECONDS`), 5 s per request | [`agent/loop.py`](../agent/loop.py) |
| Iterations per loop | 3 (`MAX_ITERATIONS`) | [`agent/loop.py`](../agent/loop.py) |
| Postings per proposal | 10 (attention budget) | [`agent/gate.py`](../agent/gate.py) |
| Proposal life | 24 h, or until the evidence is 72 h old, whichever comes first | [`agent/gate.py`](../agent/gate.py), [`AUTHOR_GATE_CONTRACT.md`](../AUTHOR_GATE_CONTRACT.md) |

## Build order

| Phase | What | Commit |
|---|---|---|
| — | The author's prediction, gate contract and first FRICTIONAL entry | `9b502db` |
| — | The author's decision D6 | `a0fba13` |
| 1 | Core copied from eng_job_5; Rule 16 verifies the SSH signature | `3641a30` |
| — | The author's public key added to `allowed-signers.txt` | `b66b54e` |
| 2 | Loop, signing in `agent.approve`, tests, README | `87dad9f` |
| 3 | Controlled failure triggered and checked independently | `1ca2785` |
| 4 | Eval sets (held-out frozen), REGISTER.md, packet stubs | `ef543d7` |
| 5 | Held-out evaluation, register tests, this packet | see `git log` |

**Remaining (the author's):**
1. `python3 -m agent.loop --live`
2. `python3 -m agent.approve <fresh proposal>`
3. `python3 -m agent.supervised_run --proposal <same>`
4. A change-after-approval check with the real key.
5. STRANGER-RUN.md and SIGN_OFF.md.
