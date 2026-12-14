# Claim-to-evidence graph

Every claim in the final report ([packet/08-artifact.md](packet/08-artifact.md)) points to a **record** and a **computation**. `python3 claims.py evidence/claims.json` recomputes each value from its record and marks it **supported**, **contradicted**, or **unsupported** (no record). Generated 2026-12-13.

```mermaid
graph LR
  C1["C1: The run evaluated 253 postings new since Dec 6"] -->|recomputed from| RC1["run-summary.json"]
  C2["C2: It skipped 97.6% of them"] -->|recomputed from| RC2["run-summary.json"]
  C3["C3: It proposed 6 postings, 2 of them escalated"] -->|recomputed from| RC3["run-summary.json"]
  C4["C4: The evaluation set of 23 postings was skipped 10"] -->|recomputed from| RC4["evalset.json"]
  C5["C5: Aditya approved 5 and deferred 1"] -->|recomputed from| RC5["db4f1202f7a087603c9e2527bd51d9e45326cc89b3fdac838ea7aba16ae09283.json"]
  C6["C6: Every acted-on posting was live in a fresh listi"] -->|recomputed from| RC6["act-proposal-batch1.json"]
  C7["C7: 5 postings went to the local review list and not"] -->|recomputed from| RC7["acted.json"]
  C8["C8: The controlled failure caught 6 dead postings am"] -->|recomputed from| RC8["result.json"]
  C9["C9: Attempt 1 of the controlled failure found no dea"] -->|recomputed from| RC9["result.json"]
  C10["C10: Changing one posting voids the real approval"] -->|recomputed from| RC10["gate-demo.json"]
  C11["C11: The agent is right about 95% of the time"] -.->|no record| XC11((unsupported))
```

| claim | status | record | computation | claimed | recomputed |
|---|---|---|---|---|---|
| C1 The run evaluated 253 postings new since Dec 6 | **supported** | `runs/20261214T002429Z/run-summary.json` | `evaluated` | 253 | 253 |
| C2 It skipped 97.6% of them | **supported** | `runs/20261214T002429Z/run-summary.json` | `100*skipped/evaluated` | 97.6 | 97.6 |
| C3 It proposed 6 postings, 2 of them escalated | **supported** | `runs/20261214T002429Z/run-summary.json` | `[proposed, escalated]` | [6, 2] | [6, 2] |
| C4 The evaluation set of 23 postings was skipped 100% | **supported** | `runs/20261214T002429Z/evalset.json` | `[evaluated, skip_rate_pct]` | [23, 100.0] | [23, 100.0] |
| C5 Aditya approved 5 and deferred 1 | **supported** | `approvals/db4f1202f7a087603c9e2527bd51d9e45326cc89b3fdac838ea7aba16ae09283.json` | `[sum(1 for v in items.values() if v == 'approve'), sum(1 for v in items.values() if v == 'defer')]` | [5, 1] | [5, 1] |
| C6 Every acted-on posting was live in a fresh listing at act time (0 dead) | **supported** | `runs/20261214T002429Z/act-proposal-batch1.json` | `len(dead) if answer == 'approve' else -1` | 0 | 0 |
| C7 5 postings went to the local review list and nothing was sent anywhere | **supported** | `runs/20261214T002429Z/acted.json` | `[len(local_review_list), sent_anywhere]` | [5, False] | [5, False] |
| C8 The controlled failure caught 6 dead postings among 65 stale ones | **supported** | `runs/controlled-failure-attempt2/result.json` | `[total_items, total_dead]` | [65, 6] | [65, 6] |
| C9 Attempt 1 of the controlled failure found no dead posting (prediction not triggered) | **supported** | `runs/controlled-failure-attempt1/result.json` | `len(dead)` | 0 | 0 |
| C10 Changing one posting voids the real approval | **supported** | `runs/20261214T002429Z/gate-demo.json` | `cases["one posting's title changed"]['answer']` | refuse | refuse |
| C11 The agent is right about 95% of the time | **unsupported** | `—` | `—` | 95 | None |

## The orphan claim, removed

**C11, "The agent is right about 95% of the time"**, was in the first draft of the report (drafted by Claude Code, as a deliberately unsupported example). It has **no record**:
- no evaluation of accuracy against hand labels was run in JS5;
- JS3's held-out numbers measure agreement with labels shaped like the filter, not accuracy.

`claims.py` marks it **unsupported**, so it was **removed from the artifact** and is kept here as the example. The final report's claims are C1–C10, all supported.

**What this graph can't show:** that the records themselves are right. It proves each number matches its file, not that the file reflects the world. The liveness check in C6 is the one claim that's re-tested against a fresh, independent source at act time.
