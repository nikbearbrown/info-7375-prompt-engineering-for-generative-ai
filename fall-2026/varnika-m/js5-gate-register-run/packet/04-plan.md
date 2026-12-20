# 04 · Plan

Packet: [01 brief](01-brief.md) · [02 data-boundary](02-data-boundary.md) · [03 action-surface map](03-action-surface-map.md) · **04 plan** · [05 gates](05-gates.md) · [06 premortem](06-premortem.md) · [07 evidence](07-evidence.md) · [08 artifact](08-artifact.md) · [09 audit-note](09-audit-note.md) · [10 transfer-reflection](10-transfer-reflection.md)

JS4's plan was written and approved before any run, with stop conditions for every edge and budgets only I can change
([../../js4-plan-evidence-memory/PLAN.md](../../js4-plan-evidence-memory/PLAN.md), sections 1, 7 and 8). JS5 reuses those
budgets unchanged (JS2's: 8 requests, 120 seconds per fetch) and adds the gate's steps. Each step produces evidence and
depends on the one before. Times are Eastern, 2026-12-13, from the commits.

| # | Step | Depends on | Stop condition | Evidence | Commit |
|---|---|---|---|---|---|
| 1 | my choices: budget 10, expiry 24 h, one live fetch (amended to three, one per step, after review finding 5) | — | — | APPROVAL.md header and v1.2 | — |
| 2 | **APPROVAL.md before any gate code** | 1 | — | [../APPROVAL.md](../APPROVAL.md) | `c344c2b1` 19:45:42 |
| 3 | byte-identical copies of JS4's code | — | a hash differs | commit message | `986ad3e3` |
| 4 | live fetch 1 (approved) | 3 | JS2's budgets; the missing board fails as planned | `../jobs/runs/2026-12-14T004551Z.*` | `4dc62410` |
| 5 | gate code and tests | 2 | — | `../js5/`, FINDINGS F1–F3 | `f1e3664d` 19:51:19 |
| 6 | the proposal (10 + 34 queued) | 4, 5 | a board outside the allow-list; a proposal already exists | [../runs/2026-12-14T004551Z/](../runs/2026-12-14T004551Z/review-sheet.md) | `2e1155ff` |
| 7 | fool attempts with expected outcomes, **before** the evaluation | — | — | [../eval/constructed.json](../eval/constructed.json) | `63692b62` |
| 8 | evaluation set | 6, 7 | — | [../eval/RESULTS.md](../eval/RESULTS.md) | `1f37c0c6` |
| 9 | **my controlled-failure prediction, before the trigger** | — | — | [../controlled-failure/PREDICTION.md](../controlled-failure/PREDICTION.md) | `bc3bc13d` 20:02:01 |
| 10 | **my decision** at my terminal | 6 | A1, A3, A5, A8 | decision file | `e9b4b599` |
| 11 | live fetch 2 (approved) and re-check | 10 | — | `../runs/…/recheck-2026-12-14T011339Z.json` | `aedfc2cb` |
| 12 | controlled failure (SEEDED) and recovery proposal | 9, 11 | — | [../controlled-failure/](../controlled-failure/README.md) | `a161b096` |
| 13 | **my reviewed recovery decision** | 12 | same as 10 | recovery decision | `6f726c8f` |
| 14 | live fetch 3 (approved); recovery applied (SEEDED); real approval applied; replay refused | 13 | A2–A9 | `../gate-evidence/`, `../approved/` | `0d986c01` |
| 15 | claim-to-evidence graph | 14 | an unsupported claim is removed, never kept | [../CLAIMS.md](../CLAIMS.md) | `b7757774`, `780e349b` |
| 16 | my review predictions, then a read-only Claude review | 15 | — | [09-audit-note.md](09-audit-note.md) | — |
| 17 | my decision: ship, narrow, defer or stop; my sign-off | 16 | — | [10-transfer-reflection.md](10-transfer-reflection.md), [../README.md](../README.md) | — |

**Replanning triggers that fired:**
- F1: the flag escalated all 10 → v2.
- F2: v2 missed "U.S. Person Required" → v3.
- F5: arrow keys broke my first decision → readline.
- F6: an apply record was overwritten → never overwrite.
- F7: the review's ten findings → the fixes listed there, including the SEEDED-proposal gate bug.

All are in [../FINDINGS.md](../FINDINGS.md).

The plan invokes the gate at steps 10–14 ([05-gates.md](05-gates.md)).
