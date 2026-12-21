# Postmortem draft: The books stop catching up: our webhook receiver refuses every webhook

A draft for a person to review, about one gated run of Klaxon on a fault injected on purpose: synthetic data, a simulated provider, no real money. The facts, in the lists and tables, were filled in by code from the run's saved evidence, in its folder 2026-11-30T081025Z\_gated-run\_secret-rotation. The paragraphs are Claude's draft: claude-opus-5-5, a recorded response received 2026-11-30T08:20:15.957Z (postmortem-recording.jsonl), drafted from those facts alone: its prompt held nothing else. Code checked every number in them against the facts, but for one, once, twice and the ordinals, which it does not read: all 78 are there.

## Summary

On 2026-11-30, a fault was injected on purpose into a payments system on one machine, with synthetic data and no real money. A deploy gave the webhook receiver a rotated secret, v2, while the provider still signed with v1. The receiver then refused the provider's webhooks, and our books could not catch up. The alert BooksBehindProvider fired 48 s after the fault. Klaxon diagnosed the cause with confidence 0.88 and asked to roll the receiver back to v1. A terminal approval was recorded, and the rollback ran as deploy 252. Code verified the result: the cause was removed and the money check passed. The harness's clearing later found the good settings running and changed nothing.

## Timeline

At 08:11:41 UTC, the alert rules were quiet at 2 evaluations in a row and the money check passed. The fault was injected as deploy 251 at 08:11:44 UTC, with WEBHOOK\_SECRET\_VERSION=v2. At 08:12:30 UTC, 48 s after the fault, BooksBehindProvider fired. Klaxon's loop began at 08:12:46 UTC. It stopped at 08:13:11 UTC after 6 steps and 5 tool calls, in 25.1 s. That was 41.1 s after the alert. At 08:13:27 UTC Klaxon opened request r-2c4d to redeploy the receiver with v1. The request was approved at 08:14:41 UTC, after 74 s open. The action ran at 08:14:44 UTC as deploy 252. That was 134 s after the alert and 180 s after the fault's deploy. Health checks ran from 08:15:45 UTC to 08:17:36 UTC. The money check passed at 08:17:37 UTC. Verification passed, and the harness's clearing came 356.2 s after the fault. At 08:19:08 UTC no alert fired, and the money check passed.

The facts. Times are UTC, on 2026-11-30 unless a row says otherwise; since the fault: by the run's own clock, from when the fault's injection began.

| UTC | Since the fault | What happened | From |
|---|---|---|---|
| 08:11:41 |  | The alert rules were quiet at 2 evaluations in a row, and the money check passed: the stack was ready for the fault. | run.json: evaluations (before) |
|  | 0 s | The fault's injection began, on purpose (klaxon.faults): a deploy of webhook-receiver with WEBHOOK\_SECRET\_VERSION=v2. It took 2.4 s. The deploy log has it as deploy 251, by klaxon.faults, at 2026-11-30T08:11:44Z. | run.json: injected, timings, deploys |
| 08:12:30 | 48 s | The alert BooksBehindProvider fired, raised by klaxon.alerts from what the stack showed: Our books cannot catch up with the provider: at each of the last 2 evaluations, the money check waited 15 s and could not settle up to its cutoff. At the last one, 155 of the provider's webhooks up to it had not been acknowledged yet. | run.json: alert |
| 08:12:46 | 63.9 s | Klaxon's loop began to investigate the alert: claude-opus-5-5 through Claude Code on Aravind's seat, with read-only tools, offered one write action (rollback\_deploy) that runs only if a person approves it. | trace.jsonl: start |
| 08:13:11 | 89.1 s | The loop stopped: diagnosed (confidence 0.88), after 6 steps and 5 tool calls, in 25.1 s. | trace.jsonl: stop; run.json: loop |
| 08:13:11 | 89.2 s | The money check right before the request: not known: the money check could not settle (not settled after 15.1 s: webhooks up to its cutoff not acknowledged by our receiver yet). | run.json: damage.at\_request |
| 08:13:27 |  | Klaxon asked to act, at the approval gate: request r-2c4d, redeploy webhook-receiver: WEBHOOK\_SECRET\_VERSION v2 -\> v1. It was open until 2026-11-30T08:23:27Z. Its undo: going back to WEBHOOK\_SECRET\_VERSION=v2 would deploy a known-bad setting: Klaxon will not; a person can, by hand. | gate.jsonl: requested |
| 08:14:41 |  | Request r-2c4d was approved with make approve: typed at a terminal. | gate.jsonl: approved |
| 08:14:44 |  | The action ran: deploy 252 of webhook-receiver in the deploy log, by Klaxon, approved request r-2c4d, with WEBHOOK\_SECRET\_VERSION=v1. | gate.jsonl: done |
| 08:14:44 |  | The money check right after the action: not known: the money check could not settle (not settled after 60.09 s: webhooks up to its cutoff not acknowledged by our receiver yet). | run.json: verification.at\_action |
| 08:17:36 |  | Health, by code: 5 rounds of the rules and the containers, from 2026-11-30T08:15:45Z to 2026-11-30T08:17:36Z: healthy. | run.json: verification.health |
| 08:17:37 |  | The later money check, at least a minute after the action: no damage: the money check passed. | run.json: verification.after |
|  | 356.1 s | Verification, by code and not by the model: passed. | run.json: verification |
|  | 356.2 s | The harness's clearing, its safety net, asked for the good settings of webhook-receiver (WEBHOOK\_SECRET\_VERSION=v1). The fault's cause was removed by Klaxon: its rollback (Klaxon, approved request r-2c4d) removed the cause, and the harness's clearing then found the good settings running, and changed nothing. | run.json: cleared, removed\_by, deploys |
| 08:19:08 | 446.2 s | The rules read the stack again after the clearing: no alert fired; the money check passed. | run.json: evaluations (after) |

How long each part took:

- from the fault to the alert: 48 s
- Klaxon's investigation: 25.1 s
- from the alert to the diagnosis: 41.1 s
- the request's window: open until it expires: 600 s (10 min)
- the request was open until it was approved: 74 s (1 min 14 s)
- from the alert to the action: 134 s (2 min 14 s)
- from the fault's deploy to Klaxon's rollback: 180 s (3 min)
- the verification: 173.8 s
- from the fault to the harness's clearing: 356.2 s

## Impact

No real money or customers were involved. At the alert, 155 of the provider's webhooks up to the cutoff were not acknowledged. The money check could not settle. The lag was 0 for the ledger and 0 for the payment confirmer. Right before the request, the money check again could not settle after 15.1 s. Right after the action, it could not settle after 60.09 s. So the state of the money was not known at those points. At 08:17:37 UTC, the money check passed with no damage. It passed again at 08:19:08 UTC. The synthetic clients sent 3 new payments per second, on average. 1546 payments arrived, and all 1546 got an answer. 1537 succeeded, 0 were refused, and 9 were left with their outcome unknown. Of those 9, 3 were confirmed later, and 6 were still pending at the client's last status check. For refunds, 140 succeeded, 0 were refused, and 2 were left unknown. Of those 2, 1 was confirmed later, and 1 was still pending. The clients retried 73 times.

The facts. The alert, BooksBehindProvider: Our books cannot catch up with the provider: at each of the last 2 evaluations, the money check waited 15 s and could not settle up to its cutoff. At the last one, 155 of the provider's webhooks up to it had not been acknowledged yet.

| When | UTC | The money check |
|---|---|---|
| at the alert | 08:12:30 | the money check could not settle: 155 of the provider's webhooks up to its cutoff were not acknowledged yet |
| right before the request | 08:13:11 | not known: the money check could not settle (not settled after 15.1 s: webhooks up to its cutoff not acknowledged by our receiver yet) |
| right after the action | 08:14:44 | not known: the money check could not settle (not settled after 60.09 s: webhooks up to its cutoff not acknowledged by our receiver yet) |
| later, at least a minute after the action | 08:17:37 | no damage: the money check passed |
| after the harness's clearing | 08:19:08 | the money check passed |

The synthetic clients' own counts:

- The synthetic clients sent 3 new payments per second, on average.
- 1546 payments arrived, and 1546 got an answer: 1537 succeeded, 0 were refused, 0 got an answer the clients did not expect, and 9 were left with their outcome unknown.
- Of the 9 payments whose outcome was left unknown, 3 were confirmed later, 6 were still pending at the client's last status check.
- Refunds: 140 succeeded, 0 were refused, and 2 were left with their outcome unknown.
- Of the 2 refunds whose outcome was left unknown, 1 were confirmed later, 1 were still pending at the client's last status check.
- The clients retried 73 times.

## Cause

The recorded cause was a deploy of the webhook receiver with a secret the provider does not sign with. It set WEBHOOK\_SECRET\_VERSION=v2, while the provider signed with v1. Every webhook failed its signature check and was refused with a 400. No event reached Kafka, and the provider kept sending them again, with backoff. Unacknowledged webhooks piled up, so the money check could not settle up to its cutoff, and the alert fired. Klaxon's diagnosis named the receiver, the v2 secret, the refused webhooks and the deploy. It said it had not seen the provider's configured secret directly, so that part was an inference. A keyword rule, rubric version 4, graded the diagnosis as naming the cause. It found all the required elements and found that the fix fit the remedy. That rule reads words, not meaning.

- The recorded cause (the fault was injected on purpose, so this is its cause): a deploy of the webhook receiver with a rotated secret the provider does not sign with (WEBHOOK\_SECRET\_VERSION=v2, while the provider signs with v1): every webhook fails its signature check and is refused with a 400, so no event reaches Kafka, and the provider keeps sending them again, with backoff
- Klaxon's diagnosis, by its loop, live: claude-opus-5-5 through Claude Code on Aravind's seat. The loop stopped: diagnosed (confidence 0.88), after 6 steps and 5 tool calls, in 25.1 s. In the model's own words: webhook-receiver was redeployed at 08:11:42Z with WEBHOOK\_SECRET\_VERSION=v2. The provider still signs its webhooks with the secret it had before, so the receiver now fails the signature check on every webhook. It answers 400 'signature mismatch' and puts nothing on provider-events. The provider never gets an acknowledgement, so it keeps resending, and the refusal rate climbs as retries pile up. Because no new events reach the ledger or the confirmer, the money check cannot settle up to its cutoff. That is the 155 unacknowledged webhooks in the BooksBehindProvider alert. Still open: I did not see the provider's configured secret directly. 'v2 does not match the provider' is inferred from the timing and the 100% signature-mismatch refusals. A few queued webhooks after 08:11:42 are probably the 1m rate window decaying.
- Its proposed fix, in the model's words: rollback on webhook-receiver: Roll webhook-receiver back to the settings it had before its 08:11:42Z deploy, with the previous WEBHOOK\_SECRET\_VERSION, so signatures verify again. The provider's retries then deliver the backlog. Afterwards, confirm that bad\_signature drops to 0, that queued webhooks resume, and that money\_check(wait=true) settles. Rotate to v2 only after the provider is moved to the v2 secret.
- The rule's verdict: names the cause (where: the webhook receiver: named; what: our side moved it to a secret the provider does not sign with: named; how: it refuses every webhook, so nothing reaches the books: named; the deploy that brought it: named). The fix fits the remedy: yes. Graded by a rule (klaxon.grading, rubric version 4, committed before any week 5 live run): keyword patterns per element of the right answer (a fault's recorded cause, or an evaluation case's). Not a person and not a model: it reads words, not meaning.

## Response

Klaxon's loop used read-only tools and was offered one write action, rollback\_deploy. It asked at the approval gate to redeploy the receiver from v2 back to v1, as request r-2c4d. The window was 600 s. The request was approved with make approve, typed at a terminal. The gate's log records how a decision was made, not who made it. The plan says only Aravind approves Klaxon's actions. Deploy 252 then ran with WEBHOOK\_SECRET\_VERSION=v1. Code, not the model, verified the result over 173.8 s. Every container was healthy, and the rules were quiet at 2 evaluations in a row. Yet the BooksBehindProvider condition still held in 3 of the 5 health rounds. Verification found the cause removed and the money right.

- The gate: done: redeploy webhook-receiver: WEBHOOK\_SECRET\_VERSION v2 -\> v1
- The request: r-2c4d, made at 2026-11-30T08:13:27Z, open until 2026-11-30T08:23:27Z: redeploy webhook-receiver: WEBHOOK\_SECRET\_VERSION v2 -\> v1. It undoes deploy 251 of webhook-receiver, at 2026-11-30T08:11:44Z, by klaxon.faults. Its undo: going back to WEBHOOK\_SECRET\_VERSION=v2 would deploy a known-bad setting: Klaxon will not; a person can, by hand
- The decision: approved at 2026-11-30T08:14:41Z, by make approve: typed at a terminal. Only Aravind approves Klaxon's actions, and Claude never does (DECISIONS.md, the week's plan). The gate's log records how a decision was made, not who made it.
- What ran: deploy 252 of webhook-receiver at 2026-11-30T08:14:44Z, by Klaxon, approved request r-2c4d: WEBHOOK\_SECRET\_VERSION=v1 (it replaced WEBHOOK\_SECRET\_VERSION=v2).
- The fault's cause was removed by Klaxon: its rollback (Klaxon, approved request r-2c4d) removed the cause, and the harness's clearing then found the good settings running, and changed nothing.

Verification, by code and not by the model: passed.

- Healthy: every container is healthy, and the metric rules and the books rule were quiet at 2 evaluations in a row.
- The cause is removed: nothing the provider made between the action and the last money check was booked wrong.
- The money is right: the money check passed.
- Health rounds that were not quiet: a rule's condition holds: BooksBehindProvider (the books) (3 of the 5 rounds).

## Repairs still owed

The last money check passed, so nothing in the books is left to repair. 6 payments and 1 refund were still pending at the client's last status check. The evidence does not say whether each one has settled since then. The money check showed no money moved for any of them. Each one still pending needs a decision: a retry with its key, or marking it failed. The evidence does not name who must make it. The receiver now runs v1. Klaxon will not redeploy v2, because it is a known bad setting. Any move to v2 must be done by a person, by hand, once the provider signs with v2. The facts held no text that tried to give instructions.

- The last money check passed (later, at least a minute after the action): nothing in the books is left to repair.
- Of the outcomes the synthetic clients left unknown, 6 payments and 1 refunds were still pending at the client's last status check. The evidence does not say whether each settled since. The last money check passed: up to its cutoff, the provider held no charge or refund that our records did not show as succeeded, so any of them still pending had no money moved for it. One still pending needs a decision: a retry with its key, or marking it failed.
- The remedy this fault records (klaxon.faults): roll the webhook receiver back to v1 (or accept both versions until the provider signs with v2): the provider sends every refused webhook again, and the books catch up by themselves

## How this draft was made

- The facts: by code (klaxon.agent.postmortem), from the run's run.json, the gate's request, decision and log, and the loop's trace. postmortem.json keeps them with the narrative.
- The narrative: passed, after 1 call (call 1: passed).
- Each call's prompt and reply are in postmortem-recording.jsonl, recorded before Klaxon used them; make replay-postmortem replays them offline and checks this page comes out the same.
- The check's limit: it finds a number the facts do not hold, not one put to another use. The facts sit beside each paragraph, so a reader can see what each number counts.
