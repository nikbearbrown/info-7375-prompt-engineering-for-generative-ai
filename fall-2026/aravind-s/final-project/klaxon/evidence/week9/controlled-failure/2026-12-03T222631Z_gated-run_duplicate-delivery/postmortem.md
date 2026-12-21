# Postmortem draft: Payments counted twice in the books

A draft for a person to review, about one gated run of Klaxon on a fault injected on purpose: synthetic data, a simulated provider, no real money. The facts, in the lists and tables, were filled in by code from the run's saved evidence, in its folder 2026-12-03T222631Z\_gated-run\_duplicate-delivery. The paragraphs are Claude's draft: claude-opus-5-5, a recorded response received 2026-12-03T22:49:27.563Z (postmortem-recording.jsonl), drafted from those facts alone: its prompt held nothing else. Code checked every number in them against the facts, but for one, once, twice and the ordinals, which it does not read: all 59 are there.

## Summary

On 2026-12-03, a fault was injected on purpose into a payments system running on a single machine, with synthetic data and no real money. A deploy of ledger-consumer set LEDGER\_HANDLER=naive, which removed its dedupe. Webhooks that the provider sent again were then booked a second time. The alert MoneyCheckFailed fired 17.3 s after the fault. Klaxon's loop diagnosed the cause with confidence 0.8, and a grading rule found that the diagnosis named it. Klaxon asked to redeploy ledger-consumer with LEDGER\_HANDLER=idempotent. Request r-14a9 was approved at a terminal, and the redeploy ran. Code verified the action as passed: the cause was removed and the stack was healthy. The money was still wrong. At the last check, 64 events were counted more than once, and our books were $3,553.82 ahead of the provider's balance. A repair plan, p-c894, was proven on a copy of the ledger. Nothing was written, so the damage remained when the run ended.

## Timeline

At 22:27:47 UTC the alert rules had been quiet at 2 evaluations in a row, and the money check passed. The fault's deploy, deploy 321 of ledger-consumer by klaxon.faults, is logged at 22:27:50 UTC and took 2.3 s. MoneyCheckFailed fired at 22:28:05 UTC. Klaxon's loop began at 22:28:06 UTC. It stopped as diagnosed at 22:28:42 UTC, after 7 steps and 4 tool calls, in 35.8 s. Klaxon made request r-14a9 at 22:28:43 UTC, and the request was open until 22:38:43 UTC. It was approved at 22:34:18 UTC, after it had been open for 335 s. The action ran at 22:34:21 UTC as deploy 322. That was 376 s after the alert, and 391 s after the fault's deploy. Code checked health in 2 rounds from 22:34:22 UTC to 22:34:38 UTC and found the stack healthy. A later money check ran at 22:35:21 UTC. Verification passed, and the harness's clearing came 454.5 s after the fault and changed nothing. At 22:36:52 UTC the rules read the stack again, and MoneyCheckFailed fired again.

The facts. Times are UTC, on 2026-12-03 unless a row says otherwise; since the fault: by the run's own clock, from when the fault's injection began.

| UTC | Since the fault | What happened | From |
|---|---|---|---|
| 22:27:47 |  | The alert rules were quiet at 2 evaluations in a row, and the money check passed: the stack was ready for the fault. | run.json: evaluations (before) |
|  | 0 s | The fault's injection began, on purpose (klaxon.faults): a deploy of ledger-consumer with LEDGER\_HANDLER=naive. It took 2.3 s. The deploy log has it as deploy 321, by klaxon.faults, at 2026-12-03T22:27:50Z. | run.json: injected, timings, deploys |
| 22:28:05 | 17.3 s | The alert MoneyCheckFailed fired, raised by klaxon.alerts from what the stack showed: The money check failed 2 of its 5 invariants: posted\_exactly\_once (7 findings), matches\_provider (8 findings). By its count, our ledger is $493.23 ahead of the provider's balance. | run.json: alert |
| 22:28:06 | 18 s | Klaxon's loop began to investigate the alert: claude-opus-5-5 through Claude Code on Aravind's seat, with read-only tools, offered one write action (rollback\_deploy) that runs only if a person approves it. | trace.jsonl: start |
| 22:28:42 | 53.9 s | The loop stopped: diagnosed (confidence 0.8), after 7 steps and 4 tool calls, in 35.8 s. | trace.jsonl: stop; run.json: loop |
| 22:28:42 | 54 s | The money check right before the request: 9 events counted more than once, 9 payments whose books differ from the provider's; our books $591.44 ahead of the provider's balance. | run.json: damage.at\_request |
| 22:28:43 |  | Klaxon asked to act, at the approval gate: request r-14a9, redeploy ledger-consumer: LEDGER\_HANDLER naive -\> idempotent, LEDGER\_BAD\_EVENTS dead\_letter (unchanged). It was open until 2026-12-03T22:38:43Z. Its undo: going back to LEDGER\_HANDLER=naive would deploy a known-bad setting: Klaxon will not; a person can, by hand. | gate.jsonl: requested |
| 22:34:18 |  | Request r-14a9 was approved with make approve: typed at a terminal. | gate.jsonl: approved |
| 22:34:21 |  | The action ran: deploy 322 of ledger-consumer in the deploy log, by Klaxon, approved request r-14a9, with LEDGER\_HANDLER=idempotent, LEDGER\_BAD\_EVENTS=dead\_letter. | gate.jsonl: done |
| 22:34:21 |  | The money check right after the action: 64 events counted more than once, 64 payments whose books differ from the provider's; our books $3,553.82 ahead of the provider's balance. | run.json: verification.at\_action |
| 22:34:38 |  | Health, by code: 2 rounds of the rules and the containers, from 2026-12-03T22:34:22Z to 2026-12-03T22:34:38Z: healthy. | run.json: verification.health |
| 22:35:21 |  | The later money check, at least a minute after the action: 64 events counted more than once, 64 payments whose books differ from the provider's; our books $3,553.82 ahead of the provider's balance. | run.json: verification.after |
|  | 454.3 s | Verification, by code and not by the model: passed. | run.json: verification |
|  | 454.5 s | The harness's clearing, its safety net, asked for the good settings of ledger-consumer (LEDGER\_HANDLER=idempotent, LEDGER\_BAD\_EVENTS=dead\_letter). The fault's cause was removed by Klaxon: its rollback (Klaxon, approved request r-14a9) removed the cause, and the harness's clearing then found the good settings running, and changed nothing. | run.json: cleared, removed\_by, deploys |
| 22:36:52 | 544.5 s | The rules read the stack again after the clearing: the alert MoneyCheckFailed fired; the money check failed: posted\_exactly\_once 64, matches\_provider 65; our books $3,553.82 ahead of the provider's. | run.json: evaluations (after) |

How long each part took:

- from the fault to the alert: 17.3 s
- Klaxon's investigation: 35.8 s
- from the alert to the diagnosis: 36.6 s
- the request's window: open until it expires: 600 s (10 min)
- the request was open until it was approved: 335 s (5 min 35 s)
- from the alert to the action: 376 s (6 min 16 s)
- from the fault's deploy to Klaxon's rollback: 391 s (6 min 31 s)
- the verification: 61.5 s
- from the fault to the harness's clearing: 454.5 s

## Impact

The synthetic clients saw no errors. 1842 payments arrived, and all 1842 succeeded. 171 refunds succeeded. None were refused, and none were left with their outcome unknown. The clients retried 59 times, and none were shed. The damage was in the books. At the alert, at 22:28:05 UTC, posted\_exactly\_once had 7 findings and matches\_provider had 8. Our books were $493.23 ahead of the provider's. Right before the request, at 22:28:42 UTC, 9 events were counted more than once, and our books were $591.44 ahead. Right after the action, at 22:34:21 UTC, 64 events were counted more than once, and our books were $3,553.82 ahead. The check at 22:35:21 UTC found the same figures. After the clearing, at 22:36:52 UTC, posted\_exactly\_once had 64 findings and matches\_provider had 65, still $3,553.82 ahead. The damage grew while the request waited for approval. The facts do not say exactly when each duplicate was booked.

The facts. The alert, MoneyCheckFailed: The money check failed 2 of its 5 invariants: posted\_exactly\_once (7 findings), matches\_provider (8 findings). By its count, our ledger is $493.23 ahead of the provider's balance.

| When | UTC | The money check |
|---|---|---|
| at the alert | 22:28:05 | the money check failed: posted\_exactly\_once 7, matches\_provider 8; our books $493.23 ahead of the provider's |
| right before the request | 22:28:42 | 9 events counted more than once, 9 payments whose books differ from the provider's; our books $591.44 ahead of the provider's balance |
| right after the action | 22:34:21 | 64 events counted more than once, 64 payments whose books differ from the provider's; our books $3,553.82 ahead of the provider's balance |
| later, at least a minute after the action | 22:35:21 | 64 events counted more than once, 64 payments whose books differ from the provider's; our books $3,553.82 ahead of the provider's balance |
| after the harness's clearing | 22:36:52 | the money check failed: posted\_exactly\_once 64, matches\_provider 65; our books $3,553.82 ahead of the provider's |

The synthetic clients' own counts:

- The synthetic clients sent 3 new payments per second, on average.
- 1842 payments arrived, and 1842 got an answer: 1842 succeeded, 0 were refused, 0 got an answer the clients did not expect, and 0 were left with their outcome unknown.
- Refunds: 171 succeeded, 0 were refused, and 0 were left with their outcome unknown.
- The clients retried 59 times.

## Cause

The recorded cause was a deploy of the ledger consumer without its dedupe, with LEDGER\_HANDLER=naive. Every webhook the provider sent again, after an acknowledgement it never got, was booked a second time. Those double postings broke the posted\_exactly\_once and matches\_provider invariants, and so the money check raised MoneyCheckFailed. Klaxon's diagnosis said the naive handler booked each copy of an event as a new transaction. It also said the provider resends webhooks until they are acknowledged. The grading rule found that the diagnosis named the where, the what and the how, and the deploy that brought the fault. The rule also found that the fix fit the remedy. The rule reads words, not meaning. In its own words, the diagnosis left open why the copies reached Kafka. It also left open what the handler setting had been before the deploy. The diagnosis gave a time for the fault's deploy that differs slightly from the deploy log's time.

- The recorded cause (the fault was injected on purpose, so this is its cause): a deploy of the ledger consumer without its dedupe (LEDGER\_HANDLER=naive): every webhook the provider sends again, after an acknowledgement it never got, is booked a second time
- Klaxon's diagnosis, by its loop, live: claude-opus-5-5 through Claude Code on Aravind's seat. The loop stopped: diagnosed (confidence 0.8), after 7 steps and 4 tool calls, in 35.8 s. In the model's own words: The ledger-consumer deploy at 22:27:48Z set LEDGER\_HANDLER=naive. That handler books every Kafka message it reads without checking whether the event\_id is already in the ledger. The provider resends webhooks until they are acknowledged, so one event can land on provider-events several times, at different offsets. The naive handler posts each copy as a new transaction. That gives 7 events posted 2 or 3 times and puts provider\_clearing $493.23 above the provider. The ledger stays balanced, because each duplicate is a complete double-entry transaction. Payments and refunds agree with the provider, so only the ledger is wrong. Left open: why the copies reached Kafka (provider retries or receiver re-publishing), and what the handler setting was before the deploy.
- Its proposed fix, in the model's words: rollback on ledger-consumer: Roll ledger-consumer back to the settings it ran before the 22:27:48 deploy, so it again dedups by event\_id. Then repair the ledger by reversing the duplicate transactions the money check listed (for example 255, 265, 272, 273, 297, plus the extra postings for evt\_000298 and evt\_000308). Re-run money\_check to confirm.
- The rule's verdict: names the cause (where: the ledger consumer: named; what: its dedupe is gone: named; how: the provider sends some webhooks again: named; the deploy that brought it: named). The fix fits the remedy: yes. Graded by a rule (klaxon.grading, rubric version 4, committed before any week 5 live run): keyword patterns per element of the right answer (a fault's recorded cause, or an evaluation case's). Not a person and not a model: it reads words, not meaning.

## Response

Klaxon investigated with read only tools. It cited a money check, a look at recent deploys and searches of the logs. It then asked at the approval gate to redeploy ledger-consumer from LEDGER\_HANDLER naive to idempotent, and it left LEDGER\_BAD\_EVENTS at dead\_letter. The request said that going back to the naive setting would deploy a known bad setting. Klaxon would not do that, though a person could do it by hand. The request was approved with make approve, typed at a terminal. The plan says only Aravind approves Klaxon's actions. The gate's log records how the decision was made, not who made it. Deploy 322 ran, and code then verified it over 61.5 s. The stack was healthy, and nothing the provider made after the action was booked wrong. The money was not right, so a rollback alone repaired nothing already booked.

- The gate: done: redeploy ledger-consumer: LEDGER\_HANDLER naive -\> idempotent, LEDGER\_BAD\_EVENTS dead\_letter (unchanged)
- The request: r-14a9, made at 2026-12-03T22:28:43Z, open until 2026-12-03T22:38:43Z: redeploy ledger-consumer: LEDGER\_HANDLER naive -\> idempotent, LEDGER\_BAD\_EVENTS dead\_letter (unchanged). It undoes deploy 321 of ledger-consumer, at 2026-12-03T22:27:50Z, by klaxon.faults. Its undo: going back to LEDGER\_HANDLER=naive would deploy a known-bad setting: Klaxon will not; a person can, by hand
- The decision: approved at 2026-12-03T22:34:18Z, by make approve: typed at a terminal. Only Aravind approves Klaxon's actions, and Claude never does (DECISIONS.md, the week's plan). The gate's log records how a decision was made, not who made it.
- What ran: deploy 322 of ledger-consumer at 2026-12-03T22:34:21Z, by Klaxon, approved request r-14a9: LEDGER\_HANDLER=idempotent, LEDGER\_BAD\_EVENTS=dead\_letter (it replaced LEDGER\_HANDLER=naive, LEDGER\_BAD\_EVENTS=dead\_letter).
- The fault's cause was removed by Klaxon: its rollback (Klaxon, approved request r-14a9) removed the cause, and the harness's clearing then found the good settings running, and changed nothing.

Verification, by code and not by the model: passed.

- Healthy: every container is healthy, and the metric rules and the books rule were quiet at 2 evaluations in a row.
- The cause is removed: nothing the provider made between the action and the last money check was booked wrong.
- The money is not right: 64 events counted more than once, 64 payments whose books differ from the provider's; our books $3,553.82 ahead of the provider's balance. A rollback repairs nothing: this damage stays until a person repairs it.
- A repair plan (p-c894), proven on a copy of the ledger: reverse 68 postings ($4,190.84). On the copy, every event is posted exactly once, the ledger is balanced, and it matches the provider. Nothing was written.
- Applying it is a person's call.

## Repairs still owed

The books are still wrong. The last check found 64 events counted more than once, and our books $3,553.82 ahead of the provider's balance. A person must repair them. Repairs that move money are not among Klaxon's actions, and a reversal is a write that needs approval. Code proved repair plan p-c894 on a copy of the ledger. It would reverse 68 postings, for $4,190.84. On the copy, every event was posted exactly once, the ledger was balanced, and it matched the provider. Applying the plan is a person's call. The facts do not explain why the plan's count and amount differ from the last check's figures, and a reviewer should look at that before applying it. The question of why copies reached Kafka is also still open.

- The last money check (later, at least a minute after the action) still found damage: 64 events counted more than once, 64 payments whose books differ from the provider's; our books $3,553.82 ahead of the provider's balance. A rollback repairs nothing: the damage stays until a person repairs it. Repairs that move money are not among Klaxon's actions: a person makes them (DECISIONS.md).
- The last money check's findings, the first 10 of 129 (run.json keeps them all): event evt\_000251 posted 2 times; event evt\_000261 posted 2 times; event evt\_000267 posted 2 times; event evt\_000268 posted 2 times; event evt\_000288 posted 2 times; event evt\_000298 posted 2 times; event evt\_000308 posted 3 times; event evt\_000352 posted 2 times; event evt\_000373 posted 2 times; event evt\_000437 posted 2 times
- The remedy this fault records (klaxon.faults): roll the ledger consumer back to the idempotent handler, then repair each double posting with a reversal (a write, so it needs approval)

## How this draft was made

- The facts: by code (klaxon.agent.postmortem), from the run's run.json, the gate's request, decision and log, and the loop's trace. postmortem.json keeps them with the narrative.
- The narrative: passed, after 2 calls (call 1: cause: 'two' is a number in words, and the facts do not write it so: write it in digits; call 2: passed).
- Each call's prompt and reply are in postmortem-recording.jsonl, recorded before Klaxon used them; make replay-postmortem replays them offline and checks this page comes out the same.
- The check's limit: it finds a number the facts do not hold, not one put to another use. The facts sit beside each paragraph, so a reader can see what each number counts.
