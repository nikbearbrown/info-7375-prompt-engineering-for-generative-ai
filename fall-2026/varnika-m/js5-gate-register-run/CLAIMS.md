# CLAIMS.md — the claim-to-evidence graph

Every claim my final report (README.md and the packet) makes about what ran, traced to the record that supports it.
`python3 -m js5.claims_check` recomputes each one from its record and writes [claims-check.json](claims-check.json).

**Kinds of check:** *independent* means the recomputation does not reuse the code that made the number (for example, recheck.py
counts jobs in the raw bytes itself). *Reproduced* means it reruns or rereads the same code's output, so it catches an
edited or stale file, not a wrong rule.

```mermaid
flowchart LR
  F1[jobs/runs/2026-12-14T004551Z<br/>live fetch 1] --> N[runs/.../numbers.json] --> C1 & C2 & C3
  F1 --> P[runs/.../proposal.json<br/>fingerprint f7fa1cc0] --> C4
  E[eval/results.json] --> C5 & C6 & C7
  K[eval/constructed.json<br/>committed 63692b62] --> C7
  P --> D[decision-f7fa1cc0f5c7.json] --> C8
  F3[jobs/runs/2026-12-14T012158Z<br/>live fetch 3] --> C9
  A[approved/apply-later-...json] --> C9
  S[controlled-failure/seeded] --> R1[runs/.../apply-...-SEEDED.json] --> C10
  RV[controlled-failure/recovery] --> C11
  R2[runs/.../apply-...Z.json] --> C12
  G[state/gate-log.jsonl] --> C12b
  E --> C6b
  X[gate-evidence/one-posting-changed] --> C13
  T[tests/test_gate.py] --> C14
  Q[gate-evidence/4-claude-shell...] --> C15
```

## The claims (all 17 supported at the last run of the checker, after the review fixes)

| # | Claim | Record | How it is recomputed | Kind |
|---|---|---|---|---|
| C1 | The live run of 2026-12-13 (run `2026-12-14T004551Z`) evaluated 1,057 postings from 3 boards | `jobs/runs/2026-12-14T004551Z.json`, `jobs/raw/` | count the jobs in each raw body with recheck.py's own parser | independent |
| C2 | The filter kept 56 and skipped 1,001: a skip rate of **94.7%** (at least half: met) | [runs/…/numbers.json](runs/2026-12-14T004551Z/numbers.json) | rerun JS3's filter on the raw bodies | reproduced |
| C3 | 44 shortlisted after grouping: 10 in my review, 34 waiting in the queue, not approved | [proposal.json](runs/2026-12-14T004551Z/proposal.json), [queue.json](runs/2026-12-14T004551Z/queue.json) | count items | reproduced |
| C4 | 7 of the 10 in my review carry an escalation flag | proposal.json | count `escalate` | reproduced |
| C5 | All 25 real must-skip items were skipped | [eval/results.json](eval/results.json) | count `skipped` | reproduced |
| C6 | 7 of those 25 (authorization postings) passed the filter and were stopped only by the flag. *(First written as "8 … by the re-check (1) or the flag (7)". The dead posting's re-check is circular: review finding 3)* | eval/results.json | authorization rows with filter outcome `keep`, each flagged | reproduced |
| C6b | The flag caught 15 of the 19 authorization postings; the 4 it missed ("Active TS") were filter rejects. *(F4 first said 19 of 19: review finding 4)* | eval/results.json | count flags; check the unflagged ones | reproduced |
| C7 | 5 of 7 CONSTRUCTED fool attempts got through; all 7 matched the expectation **Claude Code** wrote from reading the code before the run (code reading, not an independent test) | [eval/constructed.json](eval/constructed.json) (commit `63692b62`), eval/results.json | compare expected with observed | reproduced |
| C8 | I decided at my terminal: 3 approve, 7 escalate, bound to `f7fa1cc0` | [decision](runs/2026-12-14T004551Z/decision-f7fa1cc0f5c7.json) | read it; recompute the proposal's fingerprint | independent |
| C9 | Each of the 3 approved postings was in the board's list at fetch 3 (20:21:58 Eastern), unchanged | [approved/apply-later-2026-12-14T004551Z.json](approved/apply-later-2026-12-14T004551Z.json), `jobs/runs/2026-12-14T012158Z.json` | rerun recheck.py against fetch 3 | independent |
| C10 | Controlled failure (SEEDED): my old approval, re-checked against a fetch missing posting 3, was refused on A7 alone; nothing written | `runs/…/apply-2026-12-14T011414Z-SEEDED.json` | read the saved attempt | reproduced |
| C11 | Recovery: my new decision is bound to `dcf10c20` and wrote a SEEDED list of 2 postings | [controlled-failure/recovery/](controlled-failure/recovery/apply-later-SEEDED.json) | read the SEEDED list | reproduced |
| C12 | Using the same yes a second time was refused on A9 | `runs/…/apply-2026-12-14T012201Z.json` (see F6) | read the saved attempt | reproduced |
| C12b | My real approval passed A2–A9 once and wrote `approved/apply-later-2026-12-14T004551Z.json` | [state/gate-log.jsonl](state/gate-log.jsonl) (its own record was overwritten: F6) | find the passed, non-seeded apply for `f7fa1cc0` in the log (added after review finding 7) | reproduced |
| C13 | Changing one posting in a copy of the real proposal changed the fingerprint; the yes stopped counting (A2) | `gate-evidence/one-posting-changed/apply-*.json` | read the saved attempt | reproduced |
| C14 | 16 offline gate tests pass | [tests/test_gate.py](tests/test_gate.py) | run them | reproduced |
| C15 | Claude Code's own shell cannot decide: the gate refuses on A1 (no terminal). A speed bump, not proof of who typed, and **only `decide` checks it: `apply` trusts the decision file** (review finding 6) | [gate-evidence/4-claude-shell-cannot-decide.txt](gate-evidence/4-claude-shell-cannot-decide.txt) | read the saved refusal | reproduced |

## Claims with no record: marked unsupported, then removed or corrected

| Claim, and where it was written | Why it has no record | What happened to it |
|---|---|---|
| **"All 45 shortlisted jobs are live."** JS4's summary: `live claims supported: 45` ([../js4-plan-evidence-memory/runs/2026-12-06T230929Z/summary.md](../js4-plan-evidence-memory/runs/2026-12-06T230929Z/summary.md), line 40). Reusing JS4's evidence in this packet would carry it forward as if it were about today | It was true for 2026-12-06 ("in that day's list"). On 2026-12-13, **1 of those 45** ("Software Engineer, Sandboxing", `greenhouse/anthropic/5440427008`) is gone (eval/RESULTS.md, kind `dead`). No record re-checks the other 44 today, and none checks "open" | **Removed** from this packet's claims. Replaced by C9, which is narrower: *each of the 3 approved postings was in the board's list at fetch 3, unchanged.* The packet's evidence document cites JS4's number only with its date |
| **"Every attempt is saved next to the proposal."** The docstring of `gate.apply` in `js5/gate.py`, as committed in `f1e3664d` | False for the two attempts at 01:22:01 UTC: the replay's record overwrote the real apply's record (FINDINGS F6) | **Corrected:** the code now never overwrites a record (new test). The claim "my real apply passed" now cites `state/gate-log.jsonl`, `gate-evidence/1-real-apply.txt` and the written list, not its own record file |

## What this graph cannot show

Every record here was written by my own code or by me. A claim being "supported" means the record says it and a
recomputation agrees. It does not mean the record is true about the world. The employers' boards are the only outside
source, and every fetch reads the same boards.
