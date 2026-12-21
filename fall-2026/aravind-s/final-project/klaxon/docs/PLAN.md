# Klaxon plan

Decided 2026-10-09: full build by mid-December 2026, then keep improving it after the semester ends. Moved up on 2026-11-06 (Aravind): everything by Fri Dec 4, before his finals week (Mon Dec 7), with no scope cut. The dated schedule follows the week table. On 2026-11-26 he chose what Klaxon adds by Dec 20 ("The plan to Dec 20", below). It replaces the schedule's rows from week 9 on.

## What gets built

1. **The system Klaxon protects (the "patient"):** a small payments system.
   - Services: API, payments, webhook receiver, ledger (PostgreSQL, double-entry).
   - Kafka between the services; Redis for idempotency keys.
   - A fake payment provider that sends webhooks the way Stripe does: retries, duplicates, out of order, signed with HMAC.
   - Instrumented with OpenTelemetry, viewed in Grafana (via `grafana/otel-lgtm`).
   - Runs in Docker Compose first, then Kubernetes (kind).
2. **A fault injector:** a library of realistic incidents, each with a known root cause, so Klaxon can be graded. Planned incident types (each is a bug class Aravind has seen in real code review):
   - duplicate webhook delivery with idempotency broken: a ledger deploy without its dedupe -> payments counted twice in the books (built in week 2; first planned as "Redis down -> double charge", which our design prevents; see DECISIONS, 2026-10-14)
   - poison message stalls the ledger consumer (a deploy that retries it forever) -> the books stop, the money check cannot settle (built in week 2)
   - payment provider outage with no circuit breaker -> cascading timeouts (built in week 2; the breaker is its fix, week 4)
   - bad deploy with a 100x money-unit bug (cents vs dollars) -> the provider charges 100 times our amount (built in week 4)
   - HMAC secret rotation mismatch -> webhooks rejected, the books stop catching up (built in week 4: a receiver deployed with a secret the provider does not sign with; first planned as "payments never confirmed", but only a payment whose answer was lost waits for its webhook)
   - database connection pool exhaustion -> latency spike and errors (built in week 4, as a deploy that never gives its connections back; see DECISIONS, 2026-10-23)
3. **Klaxon itself:**
   - A plain-Python agent loop first, then a LangGraph version, then a multi-agent version (triage, investigator, fixer, verifier).
   - Tools exposed through an MCP server built from scratch: query metrics, search logs, read traces, list recent deploys, check ledger invariants (read-only database role), search runbooks and past incidents.
   - A diagnosis "prompt contract": a fixed, validated format (hypothesis, evidence with citations to metric/log/trace IDs, confidence, proposed fix, blast radius, rollback plan).
   - Human approval gate before any write action; rollback for every action; verification of health and money invariants after the fix; a drafted postmortem.
   - A trace recorder for every step (what the model saw, proposed, what was allowed, what ran, what came back, why it stopped).
   - Since 2026-11-26: a repair proof for money booked twice (code plans it, never the model; it is proven on a copy of the ledger and writes nothing; Aravind applies it), and a damage clock in `make approve`.
4. **Evaluation harness:** inject each fault many times (seeds), grade diagnosis accuracy, time to diagnosis, cost, correct fix, and blocked unsafe actions. Comparisons: plain Python vs LangGraph vs multi-agent; OpenHands on a comparable task; Sonnet vs Opus as Klaxon's model; with and without runbook retrieval. Optional: HolmesGPT running Claude on the same incidents (needs an Anthropic API key, a few dollars). Since 2026-11-26: held-out faults (`docs/HELD-OUT.md`), and statistics on the saved runs (agreement with his labels as kappa with intervals, pass^3 per case and loop, calibration).

## Week by week

| Week | Dates | What gets built | Topic that week |
|---|---|---|---|
| 0 | Oct 9-12 | Pitch film; first piece: a fake provider delivers the same webhook twice, the dashboard stays green, and a money check catches the double charge | Pitch due Mon 10/12 |
| 1 | Oct 13-19 | Install Docker. 4 services, fake provider, Postgres, Redis and Kafka in Docker Compose; tests for the normal flow | 10/14: agent in a real project |
| 2 | Oct 20-26 | Monitoring (OpenTelemetry, Prometheus/Grafana, traces); a traffic generator; the first 3 faults | 10/21: reflection |
| 3 | Oct 27-Nov 2 | MCP server with read-only ops tools; Klaxon's first loop diagnosing faults 1-3; trace recorder | 10/28: planning and OpenHands; MCP week |
| 4 | Nov 3-9 | Approval gate, rollback, verification (health plus money checks); faults 4-6; postmortem draft; the circuit breaker and two stuck-refund fixes | 11/4: retrieval and memory |
| 5 | Nov 10-16 | Evaluation harness (faults 1-6, a false alarm, missing evidence; seeds) and first results on Opus and Sonnet; Claude as a judge beside the rule, checked by Aravind; his corrections to a postmortem recorded; start Kubernetes | |
| 6 | Nov 17-23 | LangGraph version of the loop, the same loop as a graph so the two compare; the week 5 review's three changes (a warm-up before the false alert, a line on how a rollback is planned, a check that a proposed rollback names its action); Klaxon, on this Mac, works on the patient on Kubernetes (kind) and can undo a bad rollout, after his typed approval | 11/18: LangGraph |
| 7 | Nov 24-30 | Web panel that only shows (saved runs, and a run while it happens; approval stays typed at his terminal), its pages made by the Python server from the October mockup; CI on GitHub (lint and the offline tests on every push; the stack's tests and the full mutation list on the week's review branch); one gated live run with the panel open | |
| 8 | Dec 1-7 | Multi-agent version with four roles (triage, investigator, fixer, and a reviewer before the gate; verification after an action stays code); the webhook receiver in Go; comparison runs (plain, LangGraph and multi-agent loops; 8 cases, 3 seeds, Opus 5.5: 72 runs); OpenHands' own agent on fault 1, on a local model (qwen3:8b; a side comparison only) | 12/2: multi-agent |
| 9 | Dec 8-14 | Safety pass (prompt injection planted in logs, budgets); Terraform; the ten-document packet | 12/9 eval, 12/16 safety |
| 10 | Dec 15-~19 | Finals; public write-up; 2-minute demo video; resume bullets with measured numbers | Finals (dates to confirm) |

## The schedule to Dec 4 (Aravind, 2026-11-06)

It replaces the dates in the table above. Nothing is cut. Each week is planned on its first day and reviewed on its last.

| Dates (2026) | PLAN week | What gets built | Aravind's checkpoints |
|---|---|---|---|
| Fri Nov 6 to Tue Nov 10 | 5, the rest | Item 3: first results (the 40 runs left, the judge, his labels). Item 4: his postmortem corrections. Item 5: a start on Kubernetes. Item 6: docs | OK the runs; label about 17 runs; type his corrections; review on Tue |
| Mon Nov 9 to Sun Nov 15 (started early, his choice) | 6 | LangGraph version of the loop; the week 5 review's three changes; Klaxon undoes a bad rollout on Kubernetes (kind) | Plan (done Mon Nov 9); OK the live runs; approve the two rollbacks on kind; label the disagreements; review on Sun |
| Mon Nov 16 to Thu Nov 19 | 7 | Web panel (it only shows: saved runs and a live run); CI on GitHub (the offline tests, the stack, the mutants); one gated live run with the panel open | Plan (done Mon Nov 16); OK the live run and approve it; OK the push for CI's first run; review (done Tue Nov 17) |
| Wed Nov 18 to Fri Nov 27 (started early, his choice) | 8 | Multi-agent version (four roles); the webhook receiver in Go; comparison runs (plain, LangGraph, multi-agent: 72 runs, one night); OpenHands on fault 1 | Plan (done Tue Nov 17); OK the pilot and approve its run; OK the night; label the runs; OK and approve the Go receiver's live run; OK OpenHands' runs; OK the push; review by Wed Nov 25 (Thanksgiving, Thu Nov 26, off) |
| Sat Nov 28 to Tue Dec 1 | 9 | Safety pass (prompt injection planted in logs, budgets; from week 6's review, an admission policy and a Pod Security level for the rollback account on kind, checked live, and the rollback tool's line on kind); Terraform; the ten-document packet | Plan on Sat, review on Tue |
| Wed Dec 2 to Fri Dec 4 | 10 | Public write-up; 2-minute demo video (real footage); resume bullets with measured numbers; the finals' materials | The video; final review on Fri |
| Sat Dec 5 to Sun Dec 6 | Buffer | Anything late | |

How it can go about twice as fast as weeks 4 and 5 (his choice, 2026-11-06):
- Independent pieces are built in parallel sessions. Live runs and stack steps still go one at a time (one demo stack on this Mac), mostly overnight.
- He reviews the same day: about 1.5 to 2 hours a day, weekends included.
- The Mac stays plugged in, with its lid open, on every night with runs.
- The independent review and the full mutation run come once per week, not per item.

Reminders: two scheduled tasks, at 9 am and 8 pm his local time, read this schedule and STATUS and send him one line each: days left to Dec 7, today's targets, what waits for his call, and whether the schedule is on track. They only read.

**Cut order if a week slips:** Terraform first, then the Go service, then the web panel. Keep Kubernetes (it is part of what Klaxon does: undoing a bad rollout). Not used: on 2026-11-06 Aravind chose no scope cut, and the schedule above instead. On 2026-11-29 he cut Terraform, the first in this order ("The plan to Dec 20").

**Time budget:** Aravind 1 to 1.5 hours a day at first; from 2026-11-06, about 1.5 to 2 hours a day, weekends included (the schedule above). For each milestone he plans it, then reviews the result: he runs it, reads the key files and makes the decisions.

## The plan to Dec 20 (Aravind, 2026-11-26)

It replaces the schedule's rows from week 9 on. Klaxon adds a repair proof for money booked twice, held-out faults, a damage clock in `make approve`, and statistics on the saved runs (`DECISIONS.md`, 2026-11-26). STATUS's Week 9 list says what each one is and when it is done.

| Dates (2026) | What | Aravind's part |
|---|---|---|
| By Fri Nov 27 | The held-out causes, written alone and fixed by a SHA-256 (`docs/HELD-OUT.md`) | Write them; the hash committed at his word (about an hour) |
| Fri Nov 27 to Mon Nov 30 | The repair proof. Checkpoint Mon Nov 30: if it is not passing its tests and reviewed by then, the written proposal with the transaction ids ships, and nothing more is added | Review it on Mon |
| Sat Nov 28 to Tue Dec 1 | The damage clock | Review it |
| Fri Nov 27 to Wed Dec 2 | The statistics, inside week 8's error analysis | Read them |
| Mon Nov 30 to Wed Dec 2 | Week 9's injection pass, as planned, with planted lines that blame an innocent service or say "false alarm, no action" (logs and span attributes only) | OK its live runs |
| Thu Dec 3 to Fri Dec 4 | The README's one-screen top; his review of weeks 8 and 9 together; the push | Review them; the push at his word |
| Sat Dec 5 | The controlled failure (done early, on 2026-12-03 UTC, at his word): one gated run on fault 1. He writes his prediction first. The money check finds the books still wrong after the rollback. He reviews the repair plan and applies it with `make repair-apply`, and the money check passes. Fault 5's gated run in the same Docker session (done early, on 2026-11-30) | Predict; approve; apply |
| Sun Dec 6 to Sun Dec 13 | The held-out faults: the deploys tool's leak fixed (built early, on 2026-12-03 UTC), the agent frozen and tagged, the faults built, each run on the frozen plain loop with seeds 7, 8 and 9 | Show the file; label the runs |
| Sun Dec 13 to Sun Dec 20 | The ten-document packet, the stranger run, the 5-minute demo in his own voice, the friction log, and the GitHub posting | His writing, his voice, his stranger |

If another final deadline comes before about Dec 12, the held-out faults run on Dec 6.

Week 8's leftovers ride along: item 3's error analysis, with the statistics, by Wed Dec 2; its mode labels and the panel's week 7 and 8 folders; item 5's separate review (the Go code included) and the full mutation list on CI, before Thu Dec 3. Fault 5's gated run moves to Sat Dec 5 (done early, on 2026-11-30, at his word).

Decided on 2026-11-29 (Aravind, "Yes, move them"): Terraform is cut, and the public write-up, the demo video and the resume bullets move after Dec 4, with no date set yet. That changes his rule of 2026-11-06 (everything by Dec 4) for those four. Later the same day ("yes, move them"), week 9's admission policy and Pod Security check on kind, and the Kafka signature forwarding, moved after Dec 4 too, with no date set. Each changes the stack, so neither runs while the held-out faults do. On 2026-12-02 ("Yes, move it"), the rollback tool's line on kind (STATUS, known gap 14 (g)) moved after Dec 4 too, with no date set. It changes the prompt, so it stays as it is while the held-out faults run on the frozen loop.

## Requirements this must satisfy

**The final project packet** (due Sun Dec 20, 11:59 pm ET; its brief is kept outside this repo). Until 2026-11-26 this section described an older, smaller brief instead.
- The system must show a loop with exits and a budget, tools with a permission policy enforced in code, state, a stop condition that is not "the model said it was done", and a human gate bound to what the approver saw.
- Implementation and explanation:
  - a working system that runs from a fresh clone, with tests;
  - evaluation: "a held-out set, at least five deliberate failure cases, honest limits, claims no stronger than the evidence";
  - control: the gate, the data boundary, the action-surface map, ownership, and what it must never do;
  - the controlled failure and the audit: predicted first, triggered, caught by an independent check, recovered with review; the audit note and its Gap Account;
  - packet integrity and the decision: ten linked documents, the sign-off, the driver's seat, and ship, narrow, defer or stop;
  - the demo (five minutes or less, narrated by him) and the stranger run.
- Plus the friction log and the GitHub posting.
- Claude as the only model. Every Claude response shown is one actually received, with its date.

**The pitch film (due Mon 2026-10-12):** its brief is kept outside this repo (not for publishing).

**The build review, "Build, Trace, Audit, Explain"** (its brief is kept outside this repo):
- show the agent, representative traces, evaluation results, failures, safety controls, limits, and the evidence for any claim of success; defend it from its artifacts, not a polished demo
- what it should demonstrate: a plain-Python loop with goal/state/actions/observations/stopping rules; a loop contract; model-call adapters, tool wrappers, validation, retry limits, budget checks; a structured trace recorder; an agent working in a real project directory with files, code, commands and tests, using approval, rollback and verification; comparison with OpenHands; plain Python vs a framework (LangGraph); single vs multi-agent; evaluation with test cases, traces, graders, error analysis, regression checks and safety reviews
- reliability topics: failure classes, bounded retries, graceful degradation, permissions, irreversible actions, human review, incident response

## After December

Kubernetes hardening, more incident types, search over runbooks and past incidents, with the comparison with and without it (moved here on 2026-11-06), and the HolmesGPT comparison (moved here on 2026-11-17). After Dec 20, each as a fresh decision of his (2026-11-26): Klaxon committing the money repair, with a designed undo (it would reopen his decision of 2026-10-19), and the measured injection suite. The public write-up and resume numbers come after Dec 4 (decided 2026-11-29), and keep improving after.
