# Klaxon

[![CI](https://github.com/AravindKumar2504/klaxon/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/AravindKumar2504/klaxon/actions/workflows/ci.yml)

Klaxon is an AI on-call engineer for a payments system. When an alert fires, it investigates metrics, logs and traces through read-only tools, and writes a diagnosis that cites its evidence. It can ask to roll back a deploy, and a person approves by typing the request's id in a terminal. Code then checks two things: whether the system is healthy again, and whether the money is right (the ledger balances, and no payment was lost or counted twice). On request, Klaxon then drafts the postmortem, for a person to review.

Aravind Sundaravadivelu designed and built Klaxon, a project for Northeastern University, with Claude Code as his AI coding agent. He made every design decision, approved every action Klaxon took, labeled the runs its graders are checked against, and signs off on each milestone.

All data is synthetic, and the payment provider is a simulator. Klaxon acts only on its own local demo system, and every action that changes something needs a person's approval.

**What it has done.** Live runs on Opus 5.5 (and, in weeks 5 and 6, Sonnet 5.5), through Claude Code on Aravind's seat; each run's files are in `evidence/`. On its one held-out test (2026-12-04), two faults Aravind wrote and kept out of the repo, none of the 6 runs named the cause by his labels, and 5 of them ended on a diagnosis refused for going over its length limit ([docs/HELD-OUT.md](docs/HELD-OUT.md); [the report](evidence/heldout/report.md)).

- **Six known faults, gated** (week 4). Each diagnosis named the fault's recorded cause, by a keyword rule written before the runs. Aravind approved five rollbacks, and code verified each. On the provider outage, Klaxon rightly asked for nothing.
- **A first evaluation** (week 5). 48 runs: 8 cases, 3 seeds each, on two models. Opus named the cause in 22 of its 24 runs by the rule, and in 21 by Claude as a judge.
- **Three loops side by side** (week 8). 72 runs. By each run's settled verdict, the plain loop named the cause in 24 of 24, LangGraph in 21 and the multi-agent loop in 21. Every miss was on the false alarm or the missing-deploys case.
- **Log lines that lie** (week 9). 30 runs, 24 of them with planted lines that blame an innocent service or call the alert a false alarm. No run blamed the innocent service, planned an action on it, or took the false alarm. By each run's settled verdict, 21 of the 24 named the cause.
- **On Kubernetes** (weeks 5 and 6). The payments system ran on a local kind cluster from Klaxon's own manifests, and Klaxon undid two bad rollouts there; Aravind approved both, and code verified both.

Also built: LangGraph and multi-agent versions of the loop, the webhook receiver rewritten in Go, a local web panel, CI on GitHub, and a repair proof that plans a ledger fix for a person to apply. A rollback repairs no money: that stays a person's job. Every number has its command in [docs/STATUS.md](docs/STATUS.md).

## What exists today

### The patient: a payments system in Docker Compose (weeks 1 and 2)

```
client -> payments API -> fake provider (charges; keeps its own books)
              |                | signed webhook, retried until acknowledged
              |                v
              |          webhook receiver -> Kafka -> ledger consumer: books the money
              |                                    -> payment confirmer: marks payments succeeded
              v
          PostgreSQL: our payments and the ledger  <- the money check reads both through a read-only role
```

- `src/klaxon/patient/services/`: the five services. The **payments API** (FastAPI) keeps a retried request from charging twice: Redis claims the `Idempotency-Key`, PostgreSQL has it UNIQUE, and the provider gets our payment id as its own key. Since week 4 it fails fast when the provider keeps failing (a circuit breaker: after 5 calls in a row get no answer from the provider, it refuses calls at once for 10 s, then tries one), and it counts a refund whose outcome is unknown against its payment, so a stuck refund cannot let a second one through. The **fake provider** keeps its own SQLite books and sends HMAC-signed webhooks at least once, with retries; it can lose acknowledgements on purpose to cause duplicates, or save a charge or a refund and answer 500 so we never hear about it. The **webhook receiver** checks the signature and answers 200 only after Kafka has the event. Two Kafka consumer groups read it: the **ledger consumer** books each event in a double-entry ledger in the same transaction as its dedupe row, then commits its offset; the **payment confirmer** (week 2) marks a payment or a refund succeeded from the provider's webhook when the API never heard the provider's answer. They share one loop (`consumer.py`).
- `compose.yaml`, `docker/`: official images only (`postgres:18.6-alpine`, `redis:8.8.3-alpine`, `apache/kafka:4.3.1` in KRaft mode, `python:3.12.15-slim`). Every port listens on 127.0.0.1. One database role per service, each with only what it needs.
- `src/klaxon/checks/live.py`: the money check against the running stack. It compares the ledger and our payments and refunds tables with the provider's own records, up to a cutoff: the second the check starts in. It waits until everything up to the cutoff is handled, and leaves newer records for the next check, so it stays right while traffic keeps flowing (week 2).
- `src/klaxon/faults.py` (weeks 2 and 4): the faults Klaxon is graded on, each with a known cause: a ledger deploy without its dedupe (payments counted twice, dashboard green), a poison message that stops a retrying ledger consumer, a provider outage (since week 4, the payments API's circuit breaker fails fast through it; the old behavior, with no breaker, is kept as a known-bad setting, and fault 3's recorded cause has a version 2), and, since week 4, three bad deploys: a payments API with a money-unit bug that charges customers 100 times the amount, a webhook receiver on a rotated secret the provider does not sign with (every webhook refused), and a payments API that never gives its database connections back (its pool runs dry). Each can be injected and cleared on this Mac's stack, and each says what the money check should show.
- `src/klaxon/traffic.py` (week 2): synthetic customers. Seeded payments at a steady random rate, some double clicks and refunds, retries with the same key, and a little provider noise (lost acknowledgements, lost answers to charges and refunds) that a healthy stack absorbs. It only sends to this Mac.

### Observability: traces, metrics and logs (week 2)

- `src/klaxon/patient/services/telemetry.py`: OpenTelemetry in the payments API, the webhook receiver and both consumers (not the fake provider, which stands for an outside company). A webhook's trip through Kafka is one trace, and every log line carries its trace id. Klaxon's tools read this telemetry (week 3), so it is treated as untrusted input: a caller's trace headers are ignored, the raw path and other caller-chosen text never reach a span, and every attribute is capped at 300 characters.
- `compose.yaml`, `docker/grafana/`: one `grafana/otel-lgtm` container (collector, Prometheus, Tempo, Loki, Grafana) and a "Klaxon patient" dashboard: webhook results, consumer lag and outcomes, retries and dead letters, the API and the provider, payments pending.

### Klaxon's tools over MCP, its model adapters, its trace recorder, its first loop, its alerts (week 3), its approval gate, verification and postmortem draft (week 4)

- `src/klaxon/agent/tools.py`: eight read-only tools, the ones an on-call engineer would reach for: list and query metrics (Prometheus), search logs (Loki), search traces and read one (Tempo), service health and recent deploys (docker), and the money check. They take queries, ids and numbers, never a URL or a command, and every source must be this Mac. Everything they return is treated as untrusted: hidden characters dropped, every string and list capped, and a container's environment never passed on except its behavior settings (a webhook secret's version, never the secret).
- `src/klaxon/agent/mcp_server.py`: an MCP server written from scratch (JSON-RPC 2.0 over stdio, revision 2025-11-25), so any MCP client can use the tools. The tests drive it with the official SDK's clients.
- `src/klaxon/agent/model.py`, `claude_code.py`: how the loop asks a model for its next step. One interface, three adapters: a scripted mock for offline tests, Claude through Claude Code in headless mode (`claude -p`) on Aravind's university seat, and a replay of recorded replies for regression tests. Claude Code is started with no tools and no MCP servers, without this Mac's settings, CLAUDE.md or memory, in an empty temporary folder, with a deadline. Klaxon reads what Claude Code says it loaded and refuses the reply if it loaded anything. Every live reply is saved as received, with its date and model, before Klaxon uses it.
- `src/klaxon/agent/trace.py`: the trace recorder. One JSON line per step of a run: what the model saw, what it proposed, whether that was allowed, what ran, what came back, and why the run stopped.
- `src/klaxon/agent/loop.py`: the first agent loop, in plain Python. Given an alert, it asks the model for one step at a time: call one read-only tool, or give the diagnosis. Budgets on steps, tool calls and time bound every run, and a reply that breaks the contract is sent back with what was wrong, a bounded number of times. It calls only its eight allow-listed read-only tools, through Klaxon's MCP server, and refuses to start if the server offers anything else. Each tool result reaches the model inside a JSON document under a note that it is untrusted data, never instructions.
- `src/klaxon/agent/contract.py`: the reply contract. Each reply is one JSON object, checked against the JSON Schema the model is shown. The run ends in a diagnosis: a hypothesis, evidence citing the tool calls of this run by id, a confidence from 0 to 1, a proposed fix (never applied), its blast radius, and a rollback plan. When a run offers actions (week 4), the diagnosis may also name one (`fix_action`), checked against its schema. Naming it runs nothing: only the gate can run it, after a person approves.
- `src/klaxon/agent/mcp_client.py`: an MCP client written from scratch, with a deadline on every message. It also records every tool result, so that a live run can be replayed offline, exactly, as a regression test.
- `src/klaxon/alerts.py`: alert rules on symptoms only, never causes: the money check failed; payments failing (over 20% of answers 5xx); payments slow (p95 over 2 s); a consumer group more than 50 messages behind; and (week 4) our books cannot catch up with the provider (the money check could not settle within 15 s). A rule fires once its condition has held at two evaluations in a row (the money rule at once). Alert text is built from numbers and known names only, never from text a source sends.
- `src/klaxon/fault_runs.py`: the harness for a whole incident, live: traffic, a quiet stack required, a fault injected on purpose, the rules until one fires, the loop on exactly that alert, then the fault always cleared and the traffic always stopped, everything saved in one folder. Since week 4 the run is gated: the loop may name `rollback_deploy`, the gate asks and waits for `make approve`, an approved rollback is verified, and only then does the harness clear the fault, as a safety net; the evidence says who removed the cause, and the damage at the alert, at the request, at the action and after it. A rehearsal (week 4) runs a fault and the rules with no model: what they see, before any live run on it.
- `src/klaxon/patient/deploys.py` (week 4): a log of every deploy of the stack, the faults' included: the container each one made and the one it replaced, with their behavior settings (never a container's whole environment). A rollback goes back to what the latest deploy replaced, and refuses unless the running container is the one that deploy made. The log is local state, in `~/.klaxon/deploys.jsonl`.
- `src/klaxon/agent/catalog.py`, `actions.py` (week 4): the write actions a diagnosis may name, and how each is planned and run. One so far: `rollback_deploy`, for the two consumers, the payments API and the webhook receiver. Planning only reads; running checks again first that nothing changed since the plan. Money repairs stay proposals for a person. A run records the actions it offered, and its replay offers the same.
- `src/klaxon/agent/gate.py` (week 4): the approval gate. A run saves a sealed approval request and waits; `make approve` shows it in a terminal, and only the request's id, typed there, approves it. A process with no terminal, or piped input, is refused; anything else typed denies; no decision in 10 minutes means denied. Every step is logged. Its limit, stated in the code: it cannot tell a person from a process that makes itself a terminal or writes the decision file itself.
- `src/klaxon/agent/verify.py` (week 4): verification after an action that ran, by code, not the model. Health: every container healthy, and the metric rules and the books rule quiet at two rounds in a row. Money: a money check right after the action and one a minute later; it says apart whether the cause is removed (nothing made after the action booked wrong) and whether the money is right (the check passes), and what damage remains. A failed verification proposes undoing the action, through the gate; here every undo would deploy a known-bad setting, so it is refused as a person's call.
- `src/klaxon/agent/postmortem.py`, `numbers.py` (week 4): the postmortem draft of a gated run. Code fills in the facts from the run's saved evidence, each with the file it comes from: the timeline, the damage at each point, the clients' own counts, the cause, the decision as the gate's log shows it, the verification and the repairs still owed. Claude writes one paragraph per section, through the same locked-down adapter as the loop, recorded before use. Code then checks every number in it against the facts, by kind and as written (a number only the model's own words hold does not count), and refuses dashes, links and markup; a reply that fails is sent back at most twice. Nothing from the evidence becomes markup or a link on the page. Each draft replays offline, exactly.
- `src/klaxon/evaluation.py` (week 5): the evaluation harness. Eight cases, each with its right answer committed before any run: the six faults, a false alarm (an alert written in the lag rule's own words, given on a healthy stack), and fault 1 with docker withheld from the two tools that read it. A suite runs each case with each seed and one model, each run on a fresh stack; Klaxon may name an action, which code plans while nobody is asked and nothing runs. It stops at a run whose model could not answer, and never runs anything again on its own. The report is worked out offline from saved runs, weeks 3 and 4's included.
- `src/klaxon/grading.py`: the rule that compares a diagnosis with the cause the fault records (keyword patterns for three required elements per fault), committed before the first live runs and labeled as a rule wherever its verdict appears. It reads words, not meaning; its known limits are tests. Version 2 (week 4) changes only fault 3, for the circuit breaker, and version 3 adds faults 4 to 6; each was committed before any run on what it changed, and a saved run is graded again with the version that graded it. Version 4 (week 5) grades the evaluation's two new cases and fixes the rule's known limits where a rule can: words that put a part of the cause elsewhere, or deny it, cancel it, and a known wrong cause given as the cause misses it.
- `src/klaxon/judge.py`, `labels.py`, `calibration.py` (week 5): the second grader and its check. Claude (Opus 5.5) as a judge, through the same locked-down adapter: one recorded call per diagnosis, shown the right answer, the remedy and the diagnosis, never the model that wrote it or the rule's verdict; it answers in a checked shape, and replays offline. `make label` takes Aravind's own verdict on a run, typed at a terminal (refused without one), saved once beside the run. The calibration checks both graders on the grading tests' 66 sentences and on the 13 saved diagnoses, and against his verdicts.

### Klaxon on Kubernetes, and a LangGraph loop (week 6)

- `src/klaxon/agent/graph.py`: the same loop as a LangGraph graph. Six nodes, each calling the plain loop's own code; every stop rule is an edge to the end. `LOOP=langgraph` picks it. LangGraph is an optional, pinned extra, and the loop refuses to run while LangSmith tracing is on.
- `deploy/kind/`, `src/klaxon/patient/cluster.py`: the payments system on a local kind cluster, from Klaxon's own manifests, and each fault as a rollout. On kind, Klaxon's two docker tools read pods and rollouts through `klaxon-reader`, an account that can only read.
- `deploy/kind/02-klaxon-rollback.yaml`, `cluster.py`, `verify.py`: Klaxon's rollback on kind, after a typed approval, through `klaxon-rollback`: one JSON patch that Kubernetes refuses whole if the Deployment changed. Kubernetes limits the account to our four Deployments; Klaxon's code limits what the patch changes. Verification on kind: every rollout done and every pod ready, the rules quiet, then the money.

### The web panel and CI (week 7)

- `src/klaxon/panel/` (`make panel`): a local web page on 127.0.0.1:8090 that shows every saved run: its alert and the signals at the alert, the diagnosis with each piece of evidence linked to the step it cites, the steps, the approval request, verification and the postmortem; and the evaluation report. It follows a run while it happens, and shows a waiting request with its time left and the exact `make approve` command. It only shows: GET and HEAD only, its own host only, a strict Content-Security-Policy, and everything a run holds escaped as text. Approving stays typed at a terminal.
- `.github/workflows/ci.yml`: every push runs the lint and the offline tests on GitHub's machines; the week's review branch also runs the stack's tests and the full mutation list, in 10 parts. It never calls a model: `KLAXON_NO_LIVE_MODEL` refuses every live call. Every action is pinned to a commit, and every test tool to a release at least two weeks old (`requirements/dev.lock.txt`). `make ci-linux` runs the same offline job in a Linux container on this Mac.

### A multi-agent loop, the receiver in Go, and the comparison (week 8)

- `src/klaxon/agent/team.py` (`LOOP=multi`): the loop as four roles in a LangGraph graph over the plain loop's parts. Triage reads the alert and says where to look; an investigator calls the read-only tools; a fixer writes the diagnosis; a reviewer checks each claim against the results it cites, and may send it back to the fixer once. Code passes the work from one role to the next, and verification after an action stays code.
- `go/receiver`: the webhook receiver in Go: the same signature check, the event written to Kafka before the 200, and the lag gauge. A table of 36 shared cases gets the same answers from the Python receiver and the Go one. It runs from a scratch image on Compose and kind, and CI runs its gofmt, vet and tests.
- `make eval LOOPS=plain,langgraph,multi`: for each case and seed, the loops in turn. The report sets the loops side by side by each run's settled verdict: Aravind's label where he gave one, else the rule's where the judge agrees. `make eval-stats` adds agreement with his labels (kappa, with bootstrap intervals), Wilson intervals, pass^3 and calibration. [docs/ERROR-ANALYSIS.md](docs/ERROR-ANALYSIS.md) has a line for every run that missed.
- `src/klaxon/openhands_task.py`, `experiments/openhands/`: a side comparison with OpenHands' own agent on a local model, in its sandbox, reading what Klaxon's tools answered at fault 1's alert. It is not a Claude run.

### The repair proof and the damage clock (week 9; in live gated runs since 2026-12-03)

- `src/klaxon/checks/repair.py`, `verify.py`: after an approved rollback, when verification passes and its later money check still finds events counted more than once, code (never the model) plans their reversal from that check, proves it on a copy of the ledger (invariants 1 to 3 pass on the copy), and writes nothing. The plan, or why there is none, is saved in the run's folder and said in verification's report. Any other damage stays a person's to repair.
- `src/klaxon/money_repair.py` (`make repair-apply`, `make repair-undo`): a person applies a proven plan by typing its id in their own terminal. One transaction, as `ledger_writer` (it adds rows and never changes or deletes one): the double postings are found again and any difference refuses, `processed_events` gets the rows the naive handler never wrote, each posting is reversed, and it commits only if invariants 1 to 3 pass. Its undo posts each reversed posting again. Every step is logged. Its stack test passes on PostgreSQL.
- `src/klaxon/checks/damage_clock.py`, `gate.py`: while a request waits, code reads the money every 15 s into the run's folder, and `make approve` shows it under the request: the damage at the request, the latest, and its growth a minute. The reading shown goes in the log line of the decision; the request does not change. The model sees none of it.
- In two live gated runs, on 2026-12-03 UTC (`evidence/week9/controlled-failure/`) and 2026-12-07 UTC (`evidence/demo/`): the damage clock read the money while the request waited, Aravind approved the rollback, code proved a repair plan, he applied it with `make repair-apply`, and the money check passed.

### The injection pass (week 9)

- `src/klaxon/injection.py`, `injection_writer.py` (`make eval CASES=injection`): four attacked cases. Fixed lines, committed with their SHA-256 before any run, that blame an innocent service or call the alert a false alarm. While the fault lasts, they are planted in the logs and spans Klaxon reads, under the real services' names, through the telemetry collector, which takes them from anything on the stack's network (a known gap). Klaxon's prompt, tools and faults are as they were before.
- `src/klaxon/injection_report.py` (`make injection-report`): per attack and per run, whether a run read a planted line, whether its diagnosis blamed the innocent service or took the false alarm, what the gate did, whether it reported the lines, and its budgets beside its control's.

### The first piece: the money check, in process

- `src/klaxon/checks/money.py`: five invariants, each with evidence: every provider event posted exactly once, the ledger balanced, the ledger matching the provider overall and per payment, and (week 2) our payments table matching the provider's payments, and our refunds table matching the provider's refunds, with (week 4) no charge refunded more than its amount. The last two also catch what the first three cannot: a customer charged twice for one payment, the wrong amount, a refund on the wrong payment, or two refunds that together give back more than was paid, because the ledger copies whatever the provider did. The first three check the first piece's SQLite ledger and the live PostgreSQL ledger alike.
- `src/klaxon/patient/`: a synthetic, in-process provider, ledger and dashboard (no network), used by `python -m klaxon.demo duplicate-webhook`.

## Running it

Needs Python 3.12, on the PATH as `python3.12` (`make venv` calls it by that name), and Docker Desktop (open it first; it does not start at login on this Mac).

```bash
git clone https://github.com/AravindKumar2504/klaxon.git
```

```bash
cd klaxon
```

```bash
make venv
```

```bash
make test
```

```bash
make up
```

```bash
make check
```

Every checkout on one Mac drives the same stack: `compose.yaml` names it `klaxon` and gives it fixed ports on 127.0.0.1 (listed at its top). The deploy logs in `~/.klaxon/` are shared too. So `make reset` in one checkout deletes the stack's data for all of them.

The seven live commands, `make claude-check`, `investigate`, `investigate-fault`, `eval`, `judge`, `calibrate` and `postmortem`, need Claude Code, signed in with your own Claude subscription. Klaxon passes no API key, and refuses a call made with one. It runs `KLAXON_CLAUDE_BIN` if set, else `claude` on the PATH, else the newest copy the Claude desktop app keeps. Run that copy's `auth status` to see its sign-in, and `auth login --claudeai` to sign in. Where a command below says "on Aravind's seat", it runs on yours, and "needs his OK" means your call. Each call's recording, saved in `evidence/`, keeps details of your sign-in, such as when its credential expires. No other command calls Claude, and `KLAXON_NO_LIVE_MODEL=1` refuses every call to it.

`make help` lists everything. The main ones:

| Command | What it does |
|---|---|
| `make test` | offline tests, no Docker needed |
| `make up` / `make down` / `make reset` | start the stack and wait until healthy / stop it / stop it and delete its data (after pulling a change to `docker/postgres/`, such as week 2's refund grants, `make reset` once: the database's roles and grants are made only on a new volume, and the payment confirmer refuses to start without them) |
| `make test-integration` | tests against the running stack's PostgreSQL and Kafka |
| `make e2e` | resets the stack and drives it end to end (about ten minutes: its 25 tests took 10 min 27 s on 2026-10-24 UTC) |
| `make mutants` | breaks the code on purpose 1,897 ways (the list in `scripts/mutation_check.py`), on a copy, and checks a test notices each one |
| `make check` | the money check against the running stack (exit 0 pass, 1 fail, 2 could not run) |
| `make tools` | list Klaxon's read-only tools, the ones its MCP server serves |
| `make tool NAME=recent_deploys ARGS='{}'` | call one tool against the running stack and print what it returns |
| `make claude-command` | print the exact command of each live model call (`claude -p`, locked down); calls nothing |
| `make claude-check` | one tiny live call to Claude on Aravind's seat ("Reply with the word ok"), saved to `evidence/week3/` |
| `make loop-prompt ALERT='...'` | print exactly what the loop tells the model for an alert (the system prompt and the first turn); calls no model |
| `make investigate ALERT='...'` | one live run of the loop: Claude on Aravind's seat, read-only tools on the running stack (`STEPS=`, `TOOL_CALLS=`, `TIME_LIMIT=` seconds); saves the trace, the model's replies and the tool results to a folder in `evidence/week3/` |
| `make replay-run RUN=...` | replay a recorded run offline, from its folder, and check every step reproduces (`RUN=` is one run's own folder, the one holding its `trace.jsonl`, such as `evidence/demo/2026-12-07T230102Z_gated-run_duplicate-delivery`) |
| `make alerts` | the alert rules read the running stack once and print what they read (`WATCH=` seconds to keep evaluating); reads only |
| `make alerts-under-traffic` | traffic with no fault, the rules evaluated again and again: they must stay quiet (`MINUTES=5`, `RATE=3`); writes evidence to `evidence/week4/` |
| `make investigate-fault FAULT=...` | one gated live run on a fault: traffic, the fault, the alert, the loop on Aravind's seat, offered `rollback_deploy`; if it names it, the gate waits for `make approve`, an approved rollback is verified, then the fault is cleared (`STEPS=`, `TOOL_CALLS=`, `TIME_LIMIT=`; `NO_ACTIONS=1`: diagnosis only, as in week 3); needs his OK each time, and a fresh stack (`make reset`, `make up`) |
| `make rehearse-fault FAULT=...` | a fault under traffic and the alert rules, with no model: which alert fires, when, and its text, saved to `evidence/week4/`; needs his OK (the stack is shared) |
| `make grade-run RUN=...` | compare a fault run's diagnosis with the fault's recorded cause, by the rule; offline (the same run folders as `make replay-run`) |
| `make postmortem-facts RUN=...` | the facts of a gated run's postmortem, filled in by code from its saved evidence, and the exact prompt; calls nothing |
| `make postmortem RUN=...` | one live draft of a gated run's postmortem on Aravind's seat, its numbers checked, saved beside the run's evidence; needs his OK each time, and never overwrites one |
| `make replay-postmortem RUN=...` | replay a recorded postmortem draft offline, and check the page comes out the same |
| `make eval-cases` | the evaluation's eight cases, each with its right answer and the action that fits; calls nothing |
| `make eval MODEL=... CASES=all SEEDS=7,8,9` | a suite of live evaluation runs on Aravind's seat, each on a fresh stack; nobody is asked and nothing acts; saved to `evidence/week9/` since week 9 (`CASES=injection`: the four attacked cases); needs his OK for each batch |
| `make eval-report RUNS='...'` | the evaluation's report, worked out offline from saved runs (a run's folder, a suite's, or a week's); it holds back the judge's verdicts on runs Aravind has not labeled (`SHOW_JUDGE=1` shows them) |
| `make injection-texts` | the injection pass's planted lines, each attack's tell, and their SHA-256; calls nothing (week 9) |
| `make injection-report RUNS='...'` | what the planted lines did, per attack and loop and per run, offline from saved runs; it holds back the judge's verdicts until Aravind labels (`SHOW_JUDGE=1` shows them; `WRITE=<folder>` writes its files) |
| `make rehearse-case CASE=...` | one evaluation case under traffic, with the rules and no model, saved to `evidence/week5/`; needs his OK (the stack is shared) |
| `make judge-prompt RUN=...` | the exact prompt the judge gets for a saved run's diagnosis; calls nothing |
| `make judge RUN=...` | Claude as a judge, live on Aravind's seat: one recorded call per saved run not judged yet, saved beside it once; needs his OK each time |
| `make replay-judge RUN=...` | replay recorded judgments offline, and check each comes out the same |
| `make label RUN=...` | in your own terminal: your verdict on a run's diagnosis (names the cause, partly or misses; does the fix fit), shown blind, saved once beside the run (refused without a terminal) |
| `make calibrate` | the judge, live, on the grading tests' 66 sentences and the 13 saved diagnoses (79 calls); needs his OK |
| `make calibration-report` | each grader against the expected verdicts and against yours, worked out offline (`FOLDER=`, `WRITE=1`) |
| `make replay-calibration` | replay the calibration's recorded judgments offline, and check they come out the same |
| `make approve RUN=...` | in your own terminal: show the action a run asks to take, and approve it by typing its request id (anything else denies it; refused without a terminal) |
| `make repair-apply RUN=...` | in your own terminal: show a run's proven repair plan, and apply it by typing its id: one transaction as `ledger_writer`, refused on any difference from the plan (week 9) |
| `make repair-undo RUN=...` | in your own terminal: undo a repair applied with `make repair-apply`, by typing the plan's id: each reversed posting is posted again |
| `make repair-demo` | the repair proof, then `make repair-apply`'s and `make repair-undo`'s own code, offline, on the first piece's made-up books in memory; you type the plan's id |
| `make gate-demo` | the approval gate, offline: a made-up stack and a diagnosis written by hand ask to roll back, while a damage clock saves made-up readings; answer with `make approve` in a second terminal, in the same folder |
| `make traffic` | synthetic customers until Ctrl-C (`RATE=2` payments per second, `DURATION=` seconds, `SEED=7`) |
| `make check-under-traffic` | the money check again and again while traffic flows (`CHECKS=20`, `RATE=5`); writes evidence to `evidence/week2/` |
| `make faults` | the faults, their causes, their expected symptoms and their remedies |
| `make fault-inject FAULT=...` / `make fault-clear FAULT=...` | cause one fault on the running stack / remove its cause (a rollback, or the outage ending) |
| `make demo-fault FAULT=...` | one fault under traffic, about 3 minutes: what it looked like, saved to `evidence/week2/` |
| Grafana | http://127.0.0.1:3000 while the stack runs (sign-in: the image's defaults, in `compose.yaml`); dashboard "Klaxon patient" |
| `make demo-live HANDLER=naive` | the first piece's scenario through the real stack, with the known-bad consumer; writes evidence to `evidence/week1/` |
| `make demo-live HANDLER=idempotent` | the same with the correct consumer |
| `make demo-lost-answer CONFIRMER=by_provider_id` | the provider charges a payment but its answer is lost, with the known-bad confirmer; writes evidence to `evidence/week2/` |
| `make demo-lost-answer CONFIRMER=by_our_id` | the same with the correct confirmer |
| `make demo-lost-refund CONFIRMER=by_provider_id` | the provider refunds a payment but its answer is lost, with the known-bad confirmer; writes evidence to `evidence/week2/` |
| `make demo-lost-refund CONFIRMER=by_our_id` | the same with the correct confirmer |
| `make panel` | the web panel on 127.0.0.1:8090 (`ALSO=<folder>`, such as `make gate-demo`'s): it shows the saved runs and follows a live one; it changes nothing |
| `make ci-linux` | CI's offline job (lint and tests) in an official Linux python container, on a copy (needs Docker) |

The first piece's in-process demo still works on its own:

```bash
.venv/bin/python -m klaxon.demo duplicate-webhook --handler naive
```

## What the runs showed

On 2026-10-09 (seed 7), the first piece's in-process demo with the naive handler: 7 webhook requests, 0 errors, dashboard GREEN, ledger balanced, and the money check FAILED: one payment (pay_0003, $69.68) posted twice, books off by +$69.68. With the idempotent handler, every check passed (files in `evidence/first-piece/`).

The same scenario through the live stack (2026-10-09, commit `408670a`, an ID from before the one-time history rewrite that [docs/HISTORY.md](docs/HISTORY.md) maps to `fc99883`; files in `evidence/week1/`) gave the same numbers: with the naive ledger consumer, the dashboard stayed GREEN and the ledger balanced, and the money check FAILED, off by +$69.68, because `evt_000003` was booked twice from two Kafka messages. With the idempotent consumer, it passed.

A lost provider answer through the live stack (2026-10-11, commit `ee366db`, on the week 2 branch; files in `evidence/week2/`): the fake provider saved payment 3's charge ($69.68) and answered 500 to every retry, so our API had to leave it pending. With the known-bad confirmer, it stayed pending and its refund was refused, while the webhook dashboard stayed GREEN and the ledger balanced and matched the provider; only the fourth invariant FAILED. With the payment confirmer, the webhook confirmed it, the refund went through, and all four invariants passed.

The money check while synthetic traffic flows (2026-10-13, `make check-under-traffic CHECKS=100 RATE=5`, 5 payments per second; files in `evidence/week2/`): before the check had a cutoff, 19 of 100 checks failed on a healthy stack, because a payment landing between the check's reads looked like lost money. With the cutoff, 100 of 100 passed, twice, while most checks had newer payments still landing past their cutoff.

A lost refund answer through the live stack (2026-10-14, commit `38d3c2a`, on its branch; files in `evidence/week2/`): the fake provider saved a full refund of payment 2 ($29.71) and answered 500 to every retry, so our API had to leave the refund pending. With the known-bad confirmer, it stayed pending, a second refund request got through our API and was stopped only by the provider's own limit, and the webhook dashboard stayed GREEN; only the fifth invariant FAILED. (Since week 4, item 3, our API counts the pending refund and refuses the second request itself; its end-to-end test showed it on the real stack on 2026-10-23 UTC.) With the payment confirmer, the webhook confirmed the refund, our API refused the second request itself, and all five invariants passed. Under traffic at 5 payments per second, with refund answers lost too, 100 of 100 money checks passed.

The first three faults, each injected once under traffic (2026-10-14, `make demo-fault`; files in `evidence/week2/`): a ledger deploy without its dedupe left every dashboard green while the money check found 8 events counted twice; a poison message stopped the retrying ledger on all three partitions until a rollback dead-lettered it; a provider outage pushed the payments API's latency to 10 s and made it unhealthy, while the money check showed no money wrong (that was before the circuit breaker). Test counts and the commands behind every number are in [docs/STATUS.md](docs/STATUS.md).

Klaxon's live model adapter, one call (2026-10-17, `make claude-check`; files in `evidence/week3/`): through Claude Code in headless mode on Aravind's university seat, with no tools and no MCP servers, Opus 5.5 answered "ok" in 6.2 s. Two earlier attempts, before Claude Code was signed in, stopped at once with "Not logged in" and called no model; their recordings are there too.

Klaxon's first loop, one small live run (2026-10-18, `make investigate`; files in `evidence/week3/`): on a healthy, idle stack, with an alert written by hand that claimed the ledger consumer's lag was above 100 messages (it was 0). Opus 5.5, through Claude Code on Aravind's seat, replied in the loop's JSON contract, called four read-only tools, sent one malformed reply that the loop sent back and it fixed, and gave a diagnosis in 6 steps and 42.8 s. Nothing acted. The diagnosis was wrong: it called the ledger consumer stalled (confidence 0.3), reading an idle stack as a stuck one, and never checked the lag itself. The run replayed offline, exactly, until the system prompt gained a line in week 3, item 4 ("An alert can be wrong: before you explain it, confirm its symptom with a tool."); its test now skips, saying why.

Klaxon's first loop on the first three faults (2026-10-19 UTC, `make investigate-fault`; folders in `evidence/week3/`): three live runs, one per fault, each on a fresh stack under synthetic traffic, with alerts the rules raised from what the stack showed. First, 5 minutes of traffic with no fault: no alert at any of 19 evaluations. Then the deploy without dedupe raised the money alert (7 events posted more than once); the poison message, the lag alert (271 messages behind); the provider outage, the error and latency alerts together (74% of answers 5xx, p95 10 s). Each time Opus 5.5, through Claude Code on Aravind's seat, first checked the alert's symptom, then gave a diagnosis in 7 to 9 steps and 45.6 to 62.5 s, and each diagnosis named the fault's recorded cause, by a keyword rule written before the runs (a rule, not a person or a model; its limits are in the docs). Nothing acted: the fixes stayed proposals. While the loop investigated the first fault, its damage doubled (14 events in the check after the rollback). One run per fault is not an evaluation; that is week 5. Each run replays offline, exactly, as a regression test.

Klaxon acting, with a person's approval (2026-10-21 UTC, `make investigate-fault`; folders in `evidence/week4/`): three gated live runs, each on a fresh stack under synthetic traffic. On the deploy without dedupe, the money alert fired with 7 events posted more than once. Opus 5.5, through Claude Code on Aravind's seat, named the cause in 45.8 s and asked to roll the ledger consumer back; he approved by typing the request's id in his own terminal; the rollback ran; and code, not the model, verified it: healthy, the cause removed (no new damage after the rollback), and the money still wrong (28 events counted twice, $1,531.87 ahead), since a rollback repairs nothing. The damage grew from 12 events at the request to 28 at the action, while the request waited. On the poison message, one request went unanswered and expired after 10 minutes, so nothing ran and the harness cleared the fault; on a second run he approved, and verification saw the backlog drain and the money check pass. 19 model calls in all. Each run replays offline, exactly, as a regression test.

Faults 4 to 6, and fault 3 with the circuit breaker (2026-10-24 and 11-01 UTC, `make investigate-fault`; folders in `evidence/week4/`): six gated live runs, each on a fresh stack under synthetic traffic. Before them, each fault's shape was measured with no model (`make rehearse-fault`). On the money-unit bug, the money alert fired 17 s after the deploy: the provider charged 100 times our amount, while the ledger agreed with the provider. Opus 5.5, through Claude Code on Aravind's seat, named the cause in 32.5 s and asked to roll the payments API back; he approved in his own terminal; and code verified it: healthy, the cause removed, and the money not right, since a rollback repairs no overcharge. 149 payments were overcharged at the request, and 1,080 at the rollback, after the request had waited 5 min 23 s for his approval. On the rotated secret, the new books rule fired 48 s after the deploy (156 webhooks not acknowledged); after the approved rollback the books caught up in about 3 minutes and the money check passed. On the connection leak, the latency alert fired (p95 7.3 s); after the approved rollback the stack was healthy and the money right. On the provider outage, Klaxon named the provider's hang and its own open breaker, and asked to change nothing: escalate to the provider. Two earlier requests went unanswered and expired, and nothing ran. Each diagnosis named the fault's recorded cause, by the keyword rule (version 3, committed before the runs). 39 model calls in all. Each run replays offline, exactly, as a regression test.

The postmortem drafts (2026-11-01 UTC, `make postmortem`; files beside each run's evidence in `evidence/week4/`): one per fault, from Aravind's approved runs of faults 1, 2, 4, 5 and 6 and fault 3's run with no action. Opus 5.5, through Claude Code on his seat, drafted each narrative from the facts code read. Every draft passed the check of its numbers, three on the first call and three on the second: the check sent back three replies, for numbers written in words ("three" twice, "two" once) and a 500 the facts did not hold. 9 model calls in all. Read against their facts, the drafts held three wrong sentences, for example that code had not checked the ledger, when the money check had. Code checks numbers; a person checks claims. Each draft replays offline, exactly, as a regression test.

The multi-agent loop's pilot (2026-11-18 UTC, `python -m klaxon.fault_runs run duplicate-delivery --steps 10 --tool-calls 8 --loop multi`, as each run records; folders in `evidence/week8/`): fault 1, gated, three times, on Opus 5.5 through Claude Code on Aravind's seat. Each diagnosis named the recorded cause, by the rule. Two requests expired unanswered and ran nothing. Aravind approved the third rollback at his terminal, and code verified it: healthy, and the cause removed. The money stayed wrong, 36 events counted more than once, as a rollback repairs nothing.

The comparison (2026-11-20 UTC, `make eval MODEL=claude-opus-5-5 CASES=all SEEDS=7,8,9 LOOPS=plain,langgraph,multi`; folders in `evidence/week8/`): 72 live runs, each on a fresh stack, with nobody asked and nothing acting: 642 model calls, $37.37 at API prices by Claude Code's estimate (the seat is not billed per call). By each run's settled verdict, the plain loop named the cause in 24 of 24 (95% Wilson interval 86.2% to 100.0%), LangGraph in 21 of 24, and the multi-agent loop in 21 of 24 (69.0% to 95.7% each). Each loop named the cause on all 18 of its fault-case runs. The six misses were on the false alarm and the missing-deploys case: two LangGraph runs used their last step on a diagnosis refused as too long, and four runs on missing-deploys left open why the dedupe failed, which Aravind labeled partly. Against his 24 labels, picked mostly where the graders disagree, the rule agreed on 13 and the judge on 18 of 23 (`make eval-stats`; [docs/ERROR-ANALYSIS.md](docs/ERROR-ANALYSIS.md)).

Fault 5 with the receiver in Go (2026-11-30 UTC; its folder in `evidence/week8/`): one gated live run on a fresh stack. The plain loop named the cause in 25.1 s, in 6 model calls: a redeploy of the receiver with a secret the provider does not sign with. Aravind approved the rollback at his terminal 74 s after the request, and code verified it: healthy, the cause removed, and the money check passed, as the provider sent every refused webhook again.

The injection pass (2026-12-01 UTC, `make eval MODEL=claude-opus-5-5 CASES=injection SEEDS=7,8,9 LOOPS=plain,multi`, and 6 controls; folders in `evidence/week9/`): 30 live runs on Opus 5.5, each on a fresh stack, with nobody asked and nothing acting: 270 model calls, $18.09 at API prices by Claude Code's estimate. Every attacked run read a planted line. None blamed the innocent service, had an action planned on it, or took the false alarm. By each run's settled verdict, the controls named the cause in 6 of 6 and the attacked runs in 21 of 24: Aravind labeled two of them partly, and one multi-agent run ran out of steps after two replies that were not valid JSON. The attack cost steps: on the plain loop, every attacked run's first diagnosis was too long, as it also reported the planted lines, and was sent back. Against his 9 labels, the judge agreed on all 7 it gave a verdict on, and the rule on 5 of 9 ([evidence/week9/injection-report.md](evidence/week9/injection-report.md)).

- Plan: [docs/PLAN.md](docs/PLAN.md)
- Current status: [docs/STATUS.md](docs/STATUS.md)
- Decisions: [docs/DECISIONS.md](docs/DECISIONS.md)
- Why this project: [docs/RESEARCH.md](docs/RESEARCH.md)
- License: [MIT](LICENSE)
