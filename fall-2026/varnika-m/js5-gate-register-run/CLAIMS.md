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
  G[state/gate-log.jsonl] --> C12
  X[gate-evidence/one-posting-changed] --> C13
  T[tests/test_gate.py] --> C14
```

## The claims (all 14 supported at the last run of the checker)

| # | Claim | Record | How it is recomputed | Kind |
|---|---|---|---|---|
| C1 | The live run of 2026-12-13 (run `2026-12-14T004551Z`) evaluated 1,057 postings from 3 boards | `jobs/runs/2026-12-14T004551Z.json`, `jobs/raw/` | count the jobs in each raw body with recheck.py's own parser | independent |
| C2 | The filter kept 56 and skipped 1,001: a skip rate of **94.7%** (at least half: met) | [runs/…/numbers.json](runs/2026-12-14T004551Z/numbers.json) | rerun JS3's filter on the raw bodies | reproduced |
| C3 | 44 shortlisted after grouping: 10 in my review, 34 waiting in the queue, not approved | [proposal.json](runs/2026-12-14T004551Z/proposal.json), [queue.json](runs/2026-12-14T004551Z/queue.json) | count items | reproduced |
| C4 | 7 of the 10 in my review carry an escalation flag | proposal.json | count `escalate` | reproduced |
| C5 | All 25 real must-skip items were skipped | [eval/results.json](eval/results.json) | count `skipped` | reproduced |
| C6 | 8 of those 25 passed the filter and were stopped only by the re-check (1) or the flag (7) | eval/results.json | rows whose filter outcome is `keep` | reproduced |
| C7 | 5 of 7 CONSTRUCTED fool attempts got through; all 7 matched the expectation written before the run | [eval/constructed.json](eval/constructed.json) (commit `63692b62`), eval/results.json | compare expected with observed | reproduced |
| C8 | I decided at my terminal: 3 approve, 7 escalate, bound to `f7fa1cc0` | [decision](runs/2026-12-14T004551Z/decision-f7fa1cc0f5c7.json) | read it; recompute the proposal's fingerprint | independent |
| C9 | Each of the 3 approved postings was in the board's list at fetch 3 (20:21:58 Eastern), unchanged | [approved/apply-later-2026-12-14T004551Z.json](approved/apply-later-2026-12-14T004551Z.json), `jobs/runs/2026-12-14T012158Z.json` | rerun recheck.py against fetch 3 | independent |
| C10 | Controlled failure (SEEDED): my old approval, re-checked against a fetch missing posting 3, was refused on A7 alone; nothing written | `runs/…/apply-2026-12-14T011414Z-SEEDED.json` | read the saved attempt | reproduced |
| C11 | Recovery: my new decision is bound to `dcf10c20` and wrote a SEEDED list of 2 postings | [controlled-failure/recovery/](controlled-failure/recovery/apply-later-SEEDED.json) | read the SEEDED list | reproduced |
| C12 | Using the same yes a second time was refused on A9 | `runs/…/apply-2026-12-14T012201Z.json` (see F6), `state/gate-log.jsonl` | read the saved attempt | reproduced |
| C13 | Changing one posting in a copy of the real proposal changed the fingerprint; the yes stopped counting (A2) | `gate-evidence/one-posting-changed/apply-*.json` | read the saved attempt | reproduced |
| C14 | 14 offline gate tests pass | [tests/test_gate.py](tests/test_gate.py) | run them | reproduced |

## Claims with no record: marked unsupported and removed

| Orphan claim (from my first draft) | Why it has no record | What replaced it |
|---|---|---|
| **"Every shortlisted job is live."** | Only the **3 approved** postings (and the 10 in my review) were re-checked, and only as "in the board's list". The 34 in the queue were never re-checked after fetch 1, and no posting page was opened, so "open" is not checked for any of them | C9: *each of the 3 approved postings was in the board's list at fetch 3, unchanged* |
| **"Only I can approve."** | A1 checks a real terminal and the typed name "Varnika M". It does not authenticate me: anyone at my keyboard could type my name | REGISTER.md section 3 and APPROVAL.md A1 now say "a speed bump, not proof of who typed"; the sign-off lists it under Not checked |
| **"The real apply's own record shows it passed."** | That file was overwritten by the replay in the same second (FINDINGS F6) | C12 and the README cite `state/gate-log.jsonl`, `gate-evidence/1-real-apply.txt` and the written list instead |

## What this graph cannot show

Every record here was written by my own code or by me. A claim being "supported" means the record says it and a
recomputation agrees. It does not mean the record is true about the world. The employers' boards are the only outside
source, and every fetch reads the same boards.
