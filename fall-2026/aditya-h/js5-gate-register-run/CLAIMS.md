# Claim-to-evidence graph

Every claim in the final report ([packet/08-artifact.md](packet/08-artifact.md)) points to a **record** and a **computation**. `python3 claims.py evidence/claims.json` recomputes each value from its record and labels it:
- **supported:** the recomputed value equals the claim;
- **contradicted:** it doesn't;
- **unsupported:** there's no record;
- **by construction:** the code writes the value itself, so re-reading it proves nothing new.

Updated 2026-12-13, after the audit.

**Audit finding 5 (judged genuine), and the fix:**
- **C6** used to re-read `dead: []`, a value the gate itself writes. It's now recomputed from a **second** record: the fresh listing fetched at act time.
- **C7** ("nothing was sent") is now labeled **by construction**. The evidence that nothing *can* be sent is that there's no such code path (REGISTER "Never"; JS2's GET-only policy), not this record.

```mermaid
graph LR
  C1["C1: The first live run evaluated 253 postings new "] -->|recomputed from| RC1["run-summary.json"]
  C2["C2: It skipped 97.6% of them, all by the filter (0"] -->|recomputed from| RC2["run-summary.json"]
  C3["C3: Under gate v1 it proposed 6 postings, 2 of the"] -->|recomputed from| RC3["run-summary.json"]
  C4["C4: Evaluation set v1: 23 evaluated, 100% skipped"] -->|recomputed from| RC4["evalset-v1.json"]
  C4b["C4b: Evaluation set v2 (after the audit): 28 evalua"] -->|recomputed from| RC4b["evalset.json"]
  C5["C5: Under gate v1 Aditya approved 5 and deferred 1"] -->|recomputed from| RC5["db4f1202f7a087603c9e2527bd51d9e45326cc89b3fdac838ea7aba16ae09283.json"]
  C6["C6: Every posting acted on under v1 was in the fre"] -->|recomputed from| RC6["acted.json"]
  C7["C7: Nothing was sent anywhere"] -->|recomputed from| RC7["acted.json"]
  C8["C8: The controlled failure (attempt 2) caught 6 de"] -->|recomputed from| RC8["result.json"]
  C9["C9: Attempt 1 found no dead posting (prediction no"] -->|recomputed from| RC9["result.json"]
  C10["C10: Changing one posting voids the real approval"] -->|recomputed from| RC10["gate-demo.json"]
  C12["C12: Under gate v2 the recovery proposal had 6 item"] -->|recomputed from| RC12["run-summary.json"]
  C13["C13: Under gate v2 nothing was approvable: the act "] -->|recomputed from| RC13["act-proposal-batch1.json"]
  C11["C11: The agent is right about 95% of the time"] -.->|no record| XC11((unsupported))
```

| claim | status | record | computation | claimed | recomputed |
|---|---|---|---|---|---|
| C1 The first live run evaluated 253 postings new since Dec 6 | **supported** | `runs/20261214T002429Z/run-summary.json` | `evaluated` | 253 | 253 |
| C2 It skipped 97.6% of them, all by the filter (0 by the gate's triage) | **supported** | `runs/20261214T002429Z/run-summary.json` | `[round(100*skipped/evaluated,1), skip_reasons['triage']]` | [97.6, 0] | [97.6, 0] |
| C3 Under gate v1 it proposed 6 postings, 2 of them escalated | **supported** | `runs/20261214T002429Z/run-summary.json` | `[proposed, escalated]` | [6, 2] | [6, 2] |
| C4 Evaluation set v1: 23 evaluated, 100% skipped | **supported** | `runs/20261214T002429Z/evalset-v1.json` | `[evaluated, skip_rate_pct]` | [23, 100.0] | [23, 100.0] |
| C4b Evaluation set v2 (after the audit): 28 evaluated, 23/23 expected skips passed, 5 real conditional-sponsorship postings no longer proposed as yes | **supported** | `runs/20261214T002429Z/evalset.json` | `[evaluated, expected_skip_passed, sum(1 for r in rows if r['kind'].startswith('real kept')` | [28, 23, 5] | [28, 23, 5] |
| C5 Under gate v1 Aditya approved 5 and deferred 1 | **supported** | `approvals/db4f1202f7a087603c9e2527bd51d9e45326cc89b3fdac838ea7aba16ae09283.json` | `[sum(1 for v in items.values() if v == 'approve'), sum(1 for v in items.values() if v == '` | [5, 1] | [5, 1] |
| C6 Every posting acted on under v1 was in the fresh listing fetched at act time | **supported** | `runs/20261214T002429Z/acted.json` | `all(i['id'] in set(x for b in load('runs/20261214T002834Z/listing.json')['boards'].values(` | True | True |
| C7 Nothing was sent anywhere | **by construction** | `runs/20261214T002429Z/acted.json` | `sent_anywhere` | False | False |
| C8 The controlled failure (attempt 2) caught 6 dead postings among 65 stale ones | **supported** | `runs/controlled-failure-attempt2/result.json` | `[total_items, total_dead]` | [65, 6] | [65, 6] |
| C9 Attempt 1 found no dead posting (prediction not triggered) | **supported** | `runs/controlled-failure-attempt1/result.json` | `len(dead)` | 0 | 0 |
| C10 Changing one posting voids the real approval | **supported** | `runs/20261214T002429Z/gate-demo.json` | `cases["one posting's title changed"]['answer']` | refuse | refuse |
| C12 Under gate v2 the recovery proposal had 6 items, all escalated | **supported** | `runs/20261214T003751Z/run-summary.json` | `[proposed, escalated]` | [6, 6] | [6, 6] |
| C13 Under gate v2 nothing was approvable: the act step refused and acted on nothing | **supported** | `runs/20261214T003751Z/act-proposal-batch1.json` | `[answer, len(approved_items)]` | ['refuse', 0] | ['refuse', 0] |
| C11 The agent is right about 95% of the time | **unsupported** | `—` | `—` | 95 | None |

## The orphan claim, removed

**C11, "The agent is right about 95% of the time"**, was a candidate claim for the report. Claude Code drafted it as the test of this graph. It has **no record**:
- no accuracy evaluation against hand labels was run in JS5;
- JS3's held-out numbers measure agreement with labels shaped like the filter, not accuracy.

`claims.py` marks it **unsupported**, so it was **removed** from the artifact.

**What this graph can't show:** that the records themselves are right. It proves each number matches its file, not that the file reflects the world. C6, the act-time liveness check against a freshly fetched listing, is the claim closest to an independent check of the world.
