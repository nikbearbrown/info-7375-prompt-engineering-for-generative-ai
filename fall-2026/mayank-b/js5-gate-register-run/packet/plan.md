# plan

Packet document 4 of 10 (Ch15 L122). The evidence-producing steps, in the order they ran on 2026-12-10, with their stop conditions. Every consequential step **invokes the gate** described in [gates.md](gates.md).

| Step | Produces | Depends on | Stop condition | Budget | Replanning trigger |
|---|---|---|---|---|---|
| P0. Mayank's answers; APPROVAL, REGISTER, eval set and F1 prediction locked | JS5-CP1 `58b2c9e4` | his answers ([notes/answers-chat-2026-12-10.txt](../notes/answers-chat-2026-12-10.txt)) | no gate code before CP1 | — | an answer the questions did not settle. This happened twice (rule 3, the fill-ins), and he was asked again |
| P1. Build the gate and tests; plant the wrong versions | CP2 `15753338`, [claims/wrong-versions.txt](../claims/wrong-versions.txt) | P0 | any wrong version not caught → the gate is not finished | offline | a failing test that reveals an inherited bug (the H-1B gap) |
| P2. Stale proposal (REPLAYED Nov 30) + locked eval set (LIVE) | CP3 `ea471901` | P1 | the eval set is never edited after running | ≤ ~10 requests for the eval set | — |
| P3. Mayank approves the stale proposal knowingly → **gate** | CP4 `0be3c184` | P2 | no execute before the decision is committed | — | — |
| P4. Execute the stale approval → **gate** at the effect boundary | [runs/…f1-execute-stale](../runs/2026-12-10T09-41-32Z-f1-execute-stale/execute.json) | P3 | refusal is the expected result; nothing is planted if it passes | 63 requests | the result showed `updated`-only changes → design revision (APPROVAL §12 change 2) |
| P5. Mayank's fixes + the revision, tests first | CP5 `828b1880` | P4 | the tests fail before and pass after (`notes/fixes-tests-*`) | offline | a new test exposed the "No visa sponsorship" overlap bug → fixed in the same change |
| P6. Fresh LIVE proposal → Mayank reviews → decides → **gate** | CP6 `c1004fc1` | P5 | silence approves nothing | 4 board requests | — |
| P7. Execute → write; second-use attempt → **gate** | CP7 `5ceb2bf4` | P6 | write once, O_EXCL | 62 + 62 requests | — |
| P8. Claims recomputed; packet frozen; reviewer audit | this packet | P7 | the packet frozen by commit before the review | 1 `claude -p` call | findings judged by Mayank |

**Compared with JS4.** JS4's PLAN.md ([§1 steps](../../js4-plan-evidence-memory/PLAN.md), [§7 premortem](../../js4-plan-evidence-memory/PLAN.md)) had an S0 plan-approval gate before any run. JS5 moves the gate to the one effect: the shortlist write.
