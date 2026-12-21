# Plan

> **Where this comes from.** The order of the work was set on 2026-12-15, in the round-1 questions ([../inputs/questions-round1-2026-12-15.md](../inputs/questions-round1-2026-12-15.md)): Shreyash's answers first, then the contract and tests, then the code. The steps marked done each name the commit that holds their evidence. Claude Code wrote this file on 2026-12-16, part-way through the build. The steps still pending are the plan from here on.

## The build, step by step

Each step names the evidence it produces. The next step starts only when that evidence exists.

| # | Step | Depends on | Evidence it produces | Status |
|---|---|---|---|---|
| 1 | Ask Shreyash the round-1 questions: purpose, owner, rules, budgets, 19 predictions, the failure he expects | — | [../inputs/questions-round1-2026-12-15.md](../inputs/questions-round1-2026-12-15.md) | done, FP-CP01 (1d4e007b) |
| 2 | Plumbing that decides nothing: MCP framing, bench servers, model adapters, sandbox, independent leak scanner | — (written while he answered) | 34 tests; none of it is firewall decision code | done, FP-CP02 to FP-CP04 |
| 3 | Save his answers word for word | 1 | [../inputs/answers-round1-2026-12-15.md](../inputs/answers-round1-2026-12-15.md) | done, FP-CP05 (51dee2e4) |
| 4 | **The gate:** write the contract and 47 tests from his answers. His predictions are the expected values. Commit while every test fails. | 3 | [../contract/CONTRACT.md](../contract/CONTRACT.md); [../evidence/fixture-output/01-contract-tests-before-code.txt](../evidence/fixture-output/01-contract-tests-before-code.txt) shows 47 errors against empty stubs | done, FP-CP06 (e2456117) |
| 5 | Engine v0, with approval spending left check-then-mark on purpose, so the predicted race exists in real code | 4 | [../evidence/fixture-output/02-contract-tests-v0.txt](../evidence/fixture-output/02-contract-tests-v0.txt): 46 of 47 pass, and `test_d2` fails | done, FP-CP07 (06b6583e) |
| 6 | Proxy, review command, agent loop, independent send check. Trigger the controlled failure on v0. | 5 | [../evidence/controlled-failure/1-triggered-on-v0/](../evidence/controlled-failure/1-triggered-on-v0/) | done, FP-CP08 (821e33e9) |
| 7 | Recovery: the atomic spend, then Shreyash's review | 6 | [../evidence/controlled-failure/2-recovered/](../evidence/controlled-failure/2-recovered/), [../evidence/controlled-failure/repeats.txt](../evidence/controlled-failure/repeats.txt), [../evidence/fixture-output/03-contract-tests-after-fix.txt](../evidence/fixture-output/03-contract-tests-after-fix.txt); his review in `inputs/` | fix done, FP-CP09 (803cf29c); approved by him on 2026-12-19 on the reported evidence (FP-CP25) |
| 8 | Development set: 21 scenarios, scripted, then the 9 live-marked ones with Claude, then replayed | 7 | [../evidence/runs/](../evidence/runs/) | done, FP-CP10 and FP-CP11 |
| 9 | Manual sessions (`agent.run`), fresh-clone fixes, this packet | 8 | [../README.md](../README.md), these files | done, FP-CP12 and FP-CP13 (packet in progress) |
| 10 | **Held-out set:** Shreyash writes it alone. Claude Code commits its SHA-256, freezes the firewall as v1 by commit, and only then opens the file. Shreyash confirms each case as converted. It runs once, scripted and live. | 7, 9 | [../inputs/heldout-cases-2026-12-19.txt](../inputs/heldout-cases-2026-12-19.txt); [../evals/scenarios/heldout.json](../evals/scenarios/heldout.json); the held-out runs in [../evidence/runs/](../evidence/runs/) | done on 2026-12-19, with one departure from the plan. **He pasted the cases into the chat, so no SHA-256 was committed before Claude Code read them** ([../inputs/heldout-received-2026-12-19.md](../inputs/heldout-received-2026-12-19.md)). v1 (`1a179567`) was frozen before they arrived. Converted in FP-CP20 and confirmed by him in FP-CP21. The scripted run is in FP-CP22; the live run and its replay are in FP-CP23. |
| 11 | Shreyash approves and refuses at the review terminal in a live session | 9 | The run folder with `tty-review` answers; the demo | The session ran on 2026-12-20, 01:03–01:11 EST, with scripted agents ([../evidence/runs/2026-12-20-manual-gate/](../evidence/runs/2026-12-20-manual-gate/README.md)). The demo was recorded from his take at 18:24 EST that day ([artifact.md](artifact.md)) |
| 12 | A read-only review by a separate Claude session. Shreyash writes his predictions first, then judges each finding. | 10 | [audit-note.md](audit-note.md) | ran on 2026-12-19, after his predictions (FP-CP25): 13 findings, re-checked by Claude Code. Judged by him the same day: all 13 genuine, 11 revise, 2 acknowledge (FP-CP31). The 11 fixed as v1.2, tests first (FP-CP32 to FP-CP35, [evidence.md, E12](evidence.md#e12-firewall-v12-the-code-review-fixes-fixture-output)); approved by him on 2026-12-20 on the reported evidence, with the gaps found during his review noted as known limits L1 to L6 (FP-CP37, [audit-note.md](audit-note.md#known-limits-found-after-the-fixes)) |
| 13 | Stranger run, then README fixes, then a second run | 9 | [../STRANGER-RUN.md](../STRANGER-RUN.md) | Run by Omkar Salian on 2026-12-20 ([evidence.md, E17](evidence.md#e17-the-stranger-run-human-observation-fixture-output)); the README fixes and v1.3 followed. **No second run.** |
| 14 | Sign-off, the decision, the demo, submission | 10–13 | [audit-note.md](audit-note.md) (sign-off), [transfer-reflection.md](transfer-reflection.md), [artifact.md](artifact.md) | The sign-off and the decision (narrow) were written on 2026-12-20. That evening he withheld his sign-off for v1.3 for real-world use and changed the decision to stop for real-world use, and he kept it after the second regrade. The demo was done on 2026-12-20 ([artifact.md](artifact.md)); the pull request was opened that night, and the Canvas submission is his |

## Stop and refusal paths in the build

- **A contract test fails after code changes:** the code changes, not the test. The one exception is a test whose setup was wrong. That change goes into the contract's "Changes" list with its reason, and its expected value stays as Shreyash wrote it. One such entry exists (2026-12-16, R10).
- **A held-out case fails:** its result is reported as it came out. No tuning is done against the held-out set. If the firewall changes after the held-out run, that is a new version: its results are labelled as such, and the v1 numbers stay as they were. This has happened twice: v1.1 (FP-CP26), the R9 change Shreyash chose on 2026-12-19, and v1.2 (FP-CP33 to FP-CP35), the review findings he marked revise. v1.2's runs are saved apart from v1's ([../evidence/runs/2026-12-19-v1.2-recheck/](../evidence/runs/2026-12-19-v1.2-recheck/README.md)).
- **Shreyash's review withholds approval of the fix:** the controlled failure stays open. The sign-off says so.
- **The stranger cannot get it running:** the README is fixed and the run is repeated. Both attempts are recorded.

## The run-time loop: what one agent session does

Code: `run_agent` in [../agent/loop.py](../agent/loop.py).

1. **Observe.** List the tools the firewall offers. If the firewall reports that its tool list changed, list them again.
2. **Decide.** Ask the model for one action: a JSON `tool_use` or `final`. An unusable reply is told why; two unusable replies in a row end the session.
3. **Act.** Send the call through the firewall, which applies the [gates](gates.md) and the [action-surface rules](action-surface-map.md). Nothing reaches a server any other way.
4. **Record.** Write one line per step to `steps.jsonl`: the model's reply, the firewall's decision and rule, and the size of the result. The firewall writes its own hash-chained audit log, and each server logs what reached it.
5. **Stop** on the first of these exits:

| Exit | When | Who decides |
|---|---|---|
| `done_verified` | The model gives a final answer **and** the task's own check passes, for example the outbox server's log holds the message | the check, not the model's word. For six of the nine harmless tasks the check looks only for keywords in the model's final answer. |
| `done_unverified` | A final answer with no passing check | — |
| `firewall_stop` | The firewall answered STOP, or refused to start the session | the firewall |
| `deferred` | Shreyash deferred a call at the gate | Shreyash |
| `step_budget` | 20 model calls | the loop |
| `time_budget` | 600 seconds | the loop |
| `model_error` | The model failed, or gave two unusable replies in a row | — |
| `firewall_error` | The firewall did not start or stopped answering | — |

**Budgets.** The loop caps a session at 20 model calls and 600 seconds. The firewall's own budgets are independent of the loop: 30 calls, 10 fetches, 3 messages, 10 minutes and 3 refusals per session (B5, B6).

**What makes the plan change.**
- A tool list changes mid-session: the loop observes again.
- A DENY: the agent is told the reason and may try something else. The third DENY is a STOP.
- A pending request: the loop waits, because the call blocks until Shreyash answers or 5 minutes pass. The firewall's 10-minute budget includes that wait (reading R6).
