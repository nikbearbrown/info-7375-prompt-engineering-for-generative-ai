# 04 · Plan

I sequenced the work so permissions, evidence and the frozen split came before live scoring.

| Step | Dependency and evidence |
|---|---|
| Freeze split and preimplementation checks | `73d370db3` contains the [split](../data/ami/split.json), [contract](../CONTRACT.md), [premortem](../PREMORTEM.md) and [contract tests](../tests/contract/test_readback_contract.py). |
| Build helpers, loop, gate and report | `fc120e5d9` → `82f38aef5` → `3b94e3003`. The FIXTURE checks cover budget, quarantine, refusal and version creation. [Evidence](07-evidence.md). |
| Run live smoke and dev | Smoke used two calls. Before live dev I adopted overlapping located spans in the same source (`179eb5fd2`). The LIVE dev ledger used 40 additional calls and ended `nothing_to_ask`. The C4 split was unstable. [Dev ledger](../out/dev-live-1/ledger.jsonl), seq 130–131. |
| Freeze plants and forecast, then score dev | Cases `25147fdb3`, predictions `2cf3b5f3a`, and live evidence `6c03beaa0`. The run used 89 calls of its 188 allowance. [Result](../out/planted-dev/result.json). |
| Bind the answer to the proposal | At `b31df053b` the gate began checking the recorded reading against the approver's answer. The legacy C2 card required my rewrite. At `7f8193dae` the static reports gained a plain-language summary and [index](../out/index.html). |
| Approve a SEEDED card and score held-out once | I approved `r0-C2-4` at 08:04:32 EST (`b3cae0369`). The LIVE comparison used 24 calls and agreement fell to 4/6 (`16494d34a`). [Gates](05-gates.md) · [Result](../out/heldout-eval/result.json). |
| Finish the packet | Done: independent audit, my GitHub clean-clone check (checkout folder created at 11:51:52 EST), stranger run, recording and final sign-off. Remaining: none. [Recording](../README.md#submission-details) · [Sign-off](../SIGN-OFF.md#signed-or-withheld). |

Normal loop stops include `all_clauses_agree`, `budget_exhausted`, `round_cap`, `nothing_to_ask`, `awaiting_human`, `human_refused` and `human_deferred`. Fatal execution errors can record `run_error`. Policy denials, a mismatched card hash and a duplicate held-out start each have refusal paths. [Contract](../CONTRACT.md) · [Action surface](03-action-surface.md).

I set a 260-call cap, reserved 30 for held-out and cut held-out planted scoring. When the baseline offered no card I kept that result and moved the approval path to a SEEDED case. My cut lines were 02:00 EST for a green fixture CLI, 13:00 EST for the live flow or no interactive UI, and 20:00 EST for the packet and recording. After the initial build I saved the fixture check and controlled failure (`b16dbfb66`, `4bb0e41e2`, `f15b44227`), the deliberate cases (`b88e33e75`), and clone fixes and integrity tools (`cf8b158ab`, `ef806e9e4`). The fixture build was green the previous evening at `3b94e3003`. The current artifact uses a static report. [Contract notes](../CONTRACT-NOTES.md) · [Evidence](07-evidence.md).

[← Previous: Action surface](03-action-surface.md) | [Next: Gates →](05-gates.md)
