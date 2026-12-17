# Plan: Klaxon

**Klaxon: an AI on-call engineer for a payments system.** INFO 7375 final project, Aravind Sundaravadivelu, fall 2026. Document 4 of 10.

Draft, 2026-12-08, for Aravind's review. Drafted with Claude Code from the dated records cited below. He reviewed all of it on 2026-12-13 and asked for no changes. All of it is drafted from the record: the limits and exits in `loop.py`, and the 2026-12-03 run's `trace.jsonl`, `gate.jsonl` and `repair-plan.json` (the packet's table, [STATUS.md](klaxon/docs/STATUS.md#L1217)).

This plan was written in December, after the build. It writes down the plan Klaxon's code runs, then checks it against one run. Each section cites a record from before the build where one exists.

The course defines it: "The `plan` lays out evidence-producing steps with dependencies, stop conditions, budgets, and replanning triggers." It adds: "The plan invokes the gates." Here, steps 4 and 8 are gates, and steps 1 to 7 and step 10 run only after Aravind's OK. Each gate is in [gates.md](gates.md).

## 1. The steps

One gated run, as `python -m klaxon.fault_runs run <fault>` runs it ([fault_runs.py](klaxon/src/klaxon/fault_runs.py#L6), steps 1 to 8 of its docstring), then what follows it. Before step 1, the harness checks the model id, Claude Code and the tool server, starts synthetic traffic with a minute's warm-up, and needs two quiet evaluations of the alert rules and a passing money check. If any of that fails, no fault is injected.

Every file named below is saved in the run's own folder, unless the row says otherwise.

| Step | What it does | Evidence it produces | Depends on | Stop condition | Budget | Replanning trigger, or what hands control back to Aravind |
|---|---|---|---|---|---|---|
| 1. The alert rule fires | The rules are read every 15 s after the fault. The loop gets the alert they raised, unchanged ([fault_runs.py](klaxon/src/klaxon/fault_runs.py#L13)). | `run.json`: `alert`, `evaluations` | The harness's checks; the fault injected | An alert; or none within 180 s, and the run stops with no loop | 180 s ([fault_runs.py](klaxon/src/klaxon/fault_runs.py#L127)) | No alert: the run says so. The fault is always cleared ([fault_runs.py](klaxon/src/klaxon/fault_runs.py#L33)). |
| 2. The investigation | Claude, on his seat, makes one move per step: one call to one of 8 read-only tools on an allow-list ([loop.py](klaxon/src/klaxon/agent/loop.py#L94)), or the diagnosis. Tool results are framed as untrusted data. | `trace.jsonl`, `model-recording.jsonl`, `tool-results.jsonl` | Step 1's alert | One of nine stop reasons (section 2) | 10 steps, 8 tool calls, 600 s; 180 s a tool call | Any stop but `diagnosed`: no request is made, nobody is asked, and the fault is cleared. |
| 3. The diagnosis | Code checks every reply against the contract: one JSON object; a hypothesis of at most 1,000 characters; 1 to 10 evidence items, each citing a call that ran; a confidence from 0 to 1; a `fix_action` that names an offered action ([contract.py](klaxon/src/klaxon/agent/contract.py#L97)). A rollback fix that names no action is sent back once ([loop.py](klaxon/src/klaxon/agent/loop.py#L425)). | The trace's stop record; `run.json`: `comparison`, the rule's verdict | Step 2 | `diagnosed`; or `invalid_replies` | 2 refused replies asked again in a row; each refused reply uses a step | A diagnosis with no `fix_action`: nobody is asked. His label comes later ([gates.md](gates.md)). |
| 4. The request at the gate | Code plans the rollback from the live state, saves a sealed request, and waits for `make approve`. The damage clock reads the money every 15 s while it waits ([fault_runs.py](klaxon/src/klaxon/fault_runs.py#L19)). | `approval-request.json`, `approval-decision.json`, `gate.jsonl` (with `damage_shown`), `damage-clock.jsonl` | A diagnosis that names `rollback_deploy`; a plan code can make ([actions.py](klaxon/src/klaxon/agent/actions.py#L3)) | Approved, denied or expired. A plan code cannot make is refused, and nobody is asked. | 10 minutes ([gate.py](klaxon/src/klaxon/agent/gate.py#L68)) | His gate ([gates.md](gates.md), section 2). |
| 5. The rollback | One redeploy of one service, to the settings its latest deploy replaced. The deploy, the container and the settings are checked again under the deploy lock, right before it acts ([actions.py](klaxon/src/klaxon/agent/actions.py#L18)). | `gate.jsonl`: `running`, then `done` with the deploy, logged as by "Klaxon, approved request r-..." | An approval of this request, before it expires | Done; or refused if anything it was planned on changed | One action a run | A refused action changes nothing. |
| 6. Verification | Code, never the model: health, then the money check right after the action and again at least 60 s later. "The cause is removed" is judged apart from "the money is right" ([verify.py](klaxon/src/klaxon/agent/verify.py#L1)). | `run.json`: `verification`, `damage` at the action and after it | Step 5 done | Passed, failed or could not verify ([verify.py](klaxon/src/klaxon/agent/verify.py#L48)) | Healthy within 180 s, at 2 quiet evaluations in a row; up to 60 s for each money check to settle ([verify.py](klaxon/src/klaxon/agent/verify.py#L77), lines 77 to 80) | Failed: Klaxon proposes undoing its action and refuses it: "Undoing it is a person's call" ([gate.py](klaxon/src/klaxon/agent/gate.py#L524)). Money not right: step 7. |
| 7. The repair proof | Code plans reversals for events counted more than once, and proves them on a copy of the ledger: invariants 1 to 3. It writes nothing and calls no model ([verify.py](klaxon/src/klaxon/agent/verify.py#L52)). | `repair-plan.json`, `repair-log.jsonl` | Step 6 passed, and its later check, settled, still found damage | A proven plan; or no plan, and why | At most 200 postings and $20,000 ([repair.py](klaxon/src/klaxon/checks/repair.py#L43)) | Always: "Applying it is a person's call." |
| 8. The repair apply | Aravind types the plan's id at `make repair-apply`. One transaction as `ledger_writer`, refused on any difference from the plan ([money_repair.py](klaxon/src/klaxon/money_repair.py#L8)). | `repair-applied.json`, `repair-log.jsonl` | A proven plan; the run ended first ([DECISIONS.md](klaxon/docs/DECISIONS.md#L1282), default 3 of 2026-12-03) | Commits only if invariants 1 to 3 pass; else writes nothing | Once a plan | His gate ([gates.md](gates.md), section 2). |
| 9. The money check after | `make check`: the money check's five invariants on the live stack ([Makefile](klaxon/Makefile#L141)). | `money-check-after-repair.txt` and `.json`, beside the run's folder | Step 8 committed | A pass or a fail on each invariant | One check | It only reads. Its result goes to Aravind. |
| 10. The postmortem draft | Code fills in the facts from the run's files. Claude drafts the narrative. Code checks every number in it ([postmortem.py](klaxon/src/klaxon/agent/postmortem.py#L1)). | `postmortem.md`, `postmortem.json`, `postmortem-recording.jsonl` | The run's evidence, checked as it is read | A draft whose numbers pass; else the last reply, each failing number marked | 3 calls ([postmortem.py](klaxon/src/klaxon/agent/postmortem.py#L76)) | It runs only at his OK. An expired run gets no live draft: "Code yes, live no" (2026-11-01, [DECISIONS.md](klaxon/docs/DECISIONS.md#L614)). |
| 11. The offline replay | `make replay-run` replays the recorded run with no model and no stack ([Makefile](klaxon/Makefile#L171)). | What it prints: "Reproduced", or the differences | `trace.jsonl` and the recordings | Reproduced, or not | No model call | A run that stopped on `time_budget`, `interrupted` or `crashed` cannot be replayed ([loop.py](klaxon/src/klaxon/agent/loop.py#L878)). It checks the model's part only: not the gate, the rollback, the repair or the money check ([DECISIONS.md](klaxon/docs/DECISIONS.md#L1356)). |

## 2. Budgets and exits, from the code

**The loop's budgets** ([loop.py](klaxon/src/klaxon/agent/loop.py#L177), class `Budgets`):

| Budget | Default | Allowed | In every gated run |
|---|---|---|---|
| Steps (one model call each, refused replies included) | 12 | 2 to 50 | 10 |
| Tool calls | 10 | 1 to 50 | 8 |
| Time | 600 s | more than 0, at most 3,600 s | 600 s |
| Refused replies asked again, in a row | 2 | 0 to 5 | 2 |
| Failed model calls asked again, in a row | 1 | 0 to 3 | 1 |

Fixed limits: one tool call may take 180 s ([loop.py](klaxon/src/klaxon/agent/loop.py#L106)); the model sees at most 60,000 characters of one tool result ([mcp_server.py](klaxon/src/klaxon/agent/mcp_server.py#L38)); one reply may hold 20,000 characters ([contract.py](klaxon/src/klaxon/agent/contract.py#L38)).

**Where a gated run's budgets are set.** On the command line: `--steps 10 --tool-calls 8`, with `--seconds` left at 600 ([fault_runs.py](klaxon/src/klaxon/fault_runs.py#L1163)). The harness passes them to `Budgets` ([fault_runs.py](klaxon/src/klaxon/fault_runs.py#L1010)). Each run saves them in `run.json` and in its trace's first record. The 10 and the 8 date from 2026-10-18. A live run had shown 4 tool calls were too few to finish an investigation, and Aravind answered "Yes, all three" to three live runs of at most 10 steps, 8 tool calls and 600 s each ([DECISIONS.md](klaxon/docs/DECISIONS.md#L354)). On 2026-12-07 he kept them as default 2 of the controlled failure ("Keep them all", [DECISIONS.md](klaxon/docs/DECISIONS.md#L1286)).

**The loop's nine stop reasons**, with the code's own names and words ([trace.py](klaxon/src/klaxon/agent/trace.py#L36)):

| Stop | What the code says it means | Where it stops |
|---|---|---|
| `diagnosed` | "the model gave a diagnosis that passed validation" | [`_diagnosed`](klaxon/src/klaxon/agent/loop.py#L581) |
| `step_budget` | "the run used all its steps" | [`_out_of_budget`](klaxon/src/klaxon/agent/loop.py#L520), [`_failed`](klaxon/src/klaxon/agent/loop.py#L627), [`_tool`](klaxon/src/klaxon/agent/loop.py#L669) |
| `tool_call_budget` | "the run used all its tool calls" | [`_tool`](klaxon/src/klaxon/agent/loop.py#L669) |
| `time_budget` | "the run used all its time" | `_out_of_budget`, [`_open`](klaxon/src/klaxon/agent/loop.py#L496), `_failed`, `_tool` |
| `invalid_replies` | "too many replies in a row could not be used" | [`_invalid`](klaxon/src/klaxon/agent/loop.py#L651) |
| `model_error` | "the model gave no usable reply: an error, a timeout, or a reply Klaxon refused" | `_failed` |
| `tools_failed` | "the tool server could not start, offered a tool the loop may not use, or broke off" | `_open`, `_tool` |
| `interrupted` | "someone stopped the run" | the trace's close ([trace.py](klaxon/src/klaxon/agent/trace.py#L263)) |
| `crashed` | "the run ended on an unexpected error, or without saying why it stopped" | the trace's close |

**The exits after the loop.** The harness injects nothing on an unwell stack, runs no loop without an alert, and always clears the fault, then reads the rules again 90 s later ([fault_runs.py](klaxon/src/klaxon/fault_runs.py#L128)). The gate ends approved, denied or expired, or "stopped" when the run stops first ([gate.py](klaxon/src/klaxon/agent/gate.py#L481)). Verification ends passed, failed or could not verify. The repair proof ends with a plan, or no plan and why. The repair apply commits, or is refused and writes nothing.

**The stop condition is code's, not the model's.** The loop stops on `diagnosed` only for a reply that passed code's validation and the rollback check. An incident counts as fixed only when code's verification has passed and, after Aravind's repair, `make check` passes. Nothing the model says ends a run.

## 3. As it ran on 2026-12-03

The controlled failure: fault 1 (`duplicate-delivery`), after Aravind's prediction, which he typed and committed himself (`19d2f28`, 22:21:09 UTC, [prediction.md](klaxon/evidence/week9/controlled-failure/prediction.md)). His go-ahead: "saved the file and did some more things, continue from there" ([DECISIONS.md](klaxon/docs/DECISIONS.md#L1274)). The command, from `run.json`: `python -m klaxon.fault_runs run duplicate-delivery --steps 10 --tool-calls 8 --evidence-dir evidence/week9/controlled-failure`, at `19d2f28`, with clean code. Synthetic traffic, a simulated provider, no real money (`run.json`, `label`). The folder: [2026-12-03T222631Z_gated-run_duplicate-delivery](klaxon/evidence/week9/controlled-failure/2026-12-03T222631Z_gated-run_duplicate-delivery/).

Kinds: **code output** was written by Klaxon's code during the live run. **Recorded model output** is Claude's replies, from `claude-opus-5-5` through Claude Code on his seat, received on 2026-12-03 and saved. **Aravind's action** is what he typed, as code logged it. Times are UTC.

| Time | Step | What happened | Source | Kind |
|---|---|---|---|---|
| 22:26:30 | Start | The run began: 10 steps, 8 tool calls, 600 s; traffic at 3 payments a second, seed 7. | `run.json` | Code output |
| 22:27:50 | Fault | Deploy 321, by `klaxon.faults`: `LEDGER_HANDLER=naive`. | `run.json`, `deploys` | Code output |
| 22:28:05 | 1 | `MoneyCheckFailed`: `posted_exactly_once` 7 findings, `matches_provider` 8, the ledger $493.23 ahead of the provider. | `run.json`, `alert` | Code output |
| 22:28:06.428 | 2 | The loop started on `claude-opus-5-5`. | `trace.jsonl` line 1 | Code output |
| 22:28:09.266 to 22:28:21.082 | 2 | Calls c1 to c4: `money_check`, `recent_deploys`, then `search_logs` twice. | `trace.jsonl` lines 2, 3, 5, 6 | Recorded model output; the tools ran in code |
| 22:28:14.998 | 3 | Reply refused: "the reply is not one JSON object and nothing else". | `trace.jsonl` line 4 | Code output |
| 22:28:33.493 | 3 | Diagnosis refused: "diagnosis.hypothesis: must be at most 1000 characters (it has 1031)". | `trace.jsonl` line 7 | Code output |
| 22:28:42.047 | 3 | Diagnosis taken: the ledger consumer's deploy set `LEDGER_HANDLER=naive`; roll it back. Confidence 0.8. Stop: `diagnosed`, after 7 steps, 4 tool calls and 35.798 s. The rule (rubric version 4): "names the cause". | `trace.jsonl` lines 8 and 9; `run.json`, `comparison` | Recorded model output, checked by code |
| 22:28:42 | 4 | The damage at the request: 9 events counted more than once ($640.54), the books $591.44 ahead. | `damage-clock.jsonl` line 1 | Code output |
| 22:28:43 | 4 | Request r-14a9. It expires at 22:38:43. | [`gate.jsonl`](klaxon/evidence/week9/controlled-failure/2026-12-03T222631Z_gated-run_duplicate-delivery/gate.jsonl) line 1 | Code output |
| 22:34:18 | 4 | Aravind approved, "typed at a terminal". The reading shown: 58 events counted more than once ($3,680.94), the books $3,043.92 ahead, from 22:33:31, 13 s old. | `gate.jsonl` line 2, `damage_shown` | Aravind's action |
| 22:34:21 | 5 | The rollback: deploy 322, `LEDGER_HANDLER=idempotent`, by "Klaxon, approved request r-14a9". | `gate.jsonl` line 5 | Code output |
| 22:34:21 and 22:35:21 | 6 | Healthy at 2 rounds (22:34:22, 22:34:38). Right after the action and a minute later: 64 events counted more than once, the books $3,553.82 ahead. Verdict: passed. Said: "The money is not right". | `run.json`, `verification` | Code output |
| 22:35:22 | 7 | Plan p-c894: reverse 68 postings, $4,190.84. Proven on a copy of the ledger. Nothing written. | `repair-plan.json`; `repair-log.jsonl` line 1 | Code output |
| 22:36:52 | Clearing | The clearing changed nothing. The rules read the stack once more: still 64 events and $3,553.82. | [STATUS.md](klaxon/docs/STATUS.md#L1131) | Code output, as STATUS records it |
| 22:40:02 | 8 | Aravind typed p-c894. 68 postings reversed (#2082 to #2149), 1,229 `processed_events` rows added, invariants 1 to 3 passed, committed. | `repair-applied.json`; `repair-log.jsonl` lines 2 to 7 | Aravind's action; code output |
| 22:40:18 | 9 | `make check`: all 5 invariants PASS. The ledger and the provider both at $93,660.43. | [money-check-after-repair.txt](klaxon/evidence/week9/controlled-failure/money-check-after-repair.txt) | Code output |
| After 22:40:57 | 11 | `make replay-run`: "Reproduced: the same prompts, replies, decisions, tool results and stop as the recorded run." | [STATUS.md](klaxon/docs/STATUS.md#L1136) | Code output, offline |
| 22:48:43 to 22:49:27 | 10 | At his word ("Yes, draft it"): the postmortem draft. It passed its number check on its second call: 59 numbers. | [STATUS.md](klaxon/docs/STATUS.md#L1137); `postmortem.md` | Recorded model output, checked by code |

Against the budgets: 7 of 10 steps, 4 of 8 tool calls, 35.798 of 600 s. The request waited 5 min 35 s of its 10 minutes ([STATUS.md](klaxon/docs/STATUS.md#L1127)). Model calls in all: 9, $0.62 by Claude Code's estimate at API prices; the seat is not billed per call ([STATUS.md](klaxon/docs/STATUS.md#L1138)). His prediction said the money check would fail on `posted_exactly_once` and `matches_provider` (`prediction.md` line 17). The alert above names those two.

## 4. Replanning triggers that fired

Klaxon has no code that changes its own plan. A trigger hands control back to Aravind, and each change below was his call. In the 2026-12-03 run, none fired: the two refused replies were asked again within the retry budget.

| Date | What the record showed | His words | What changed |
|---|---|---|---|
| 2026-10-18 | A live run had shown 4 tool calls were too few to finish an investigation. | "Yes, all three" | Fault runs of at most 10 steps, 8 tool calls and 600 s ([DECISIONS.md](klaxon/docs/DECISIONS.md#L354)). |
| 2026-10-21 | Request r-7b3b expired, unanswered while he asked what the step was ([STATUS.md](klaxon/docs/STATUS.md#L199)). | "how will I know what to approve or to deny?", then "okay rerun it now" | The fault ran again, and he approved r-af6d ([DECISIONS.md](klaxon/docs/DECISIONS.md#L501)). |
| 2026-10-24 | Request r-7077 expired unanswered. | "Rerun fault 4 now" | The fault ran again, and he approved r-742c at 08:33:15 ([DECISIONS.md](klaxon/docs/DECISIONS.md#L594)). |
| 2026-11-01 | Three requests had expired in week 4. | "Code yes, live no" | No live postmortem draft for an expired run ([DECISIONS.md](klaxon/docs/DECISIONS.md#L614)). |
| 2026-11-09 | A week 5 diagnosis proposed a rollback and named no action: "its gate then planned nothing and asked nobody" ([loop.py](klaxon/src/klaxon/agent/loop.py#L422)). | "Add the check in week 6" | Such a diagnosis is sent back once ([DECISIONS.md](klaxon/docs/DECISIONS.md#L859)). |
| 2026-11-26 | Verification passed while the money stayed wrong (week 4, fault 1: 28 events, $1,531.87). Damage grew while a request waited (week 4, fault 4: 149 to 1,080 overcharged payments in 5 min 23 s) ([DECISIONS.md](klaxon/docs/DECISIONS.md#L1103)). | "Yes, go with it" | Steps 7 and 8, the damage clock in `make approve`, and held-out faults ([DECISIONS.md](klaxon/docs/DECISIONS.md#L1093)). |
| 2026-12-04 | On the held-out faults, 5 of 6 runs ended with no diagnosis. Each last reply had a hypothesis over 1,000 characters (1,106 to 1,276) ([STATUS.md](klaxon/docs/STATUS.md#L1187)). | "Yes, keep it" | Nothing: the result stands, and the agent stays frozen ([DECISIONS.md](klaxon/docs/DECISIONS.md#L1325)). |

## 5. Links

- [gates.md](gates.md): steps 4 and 8, and the OK before each live run, each postmortem draft and each push.
- [brief.md](brief.md), section 6: the five success tests. The steps above save the files they read.
- [evidence.md](evidence.md), sections 4 and 5: the results of the runs of 2026-12-03 and 2026-12-07, labeled by kind.
- [pre-mortem.md](pre-mortem.md), section 2: his prediction of 2026-12-03, checked part by part against the run.
- [action-surface-map.md](action-surface-map.md), section 2: what Klaxon can read and write, and who must approve each write.

---

**Draft notes (removed before the freeze):**
- Aravind reviewed all of it on 2026-12-13 and asked for no changes.
- Not verified: who typed `make check` at 22:40:18. STATUS records the command and its output, not who ran it, and its exit code was not captured ([STATUS.md](klaxon/docs/STATUS.md#L1134)).
- Two times differ. The model's diagnosis puts the fault's deploy at 22:27:48Z; the deploy log in `run.json` says 22:27:50. The film review found the same kind of gap on 2026-12-07: the model quoted the container's start time ([DECISIONS.md](klaxon/docs/DECISIONS.md#L1357)). This plan uses the deploy log's time.
- Trace times keep their milliseconds as saved. The other times are whole seconds, as their files save them.
- Every link to another packet document was opened on 2026-12-08, after all seven drafts existed, and its section says what the link says. Check them again at the freeze.
