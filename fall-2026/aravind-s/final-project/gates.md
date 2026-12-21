# Gates: Klaxon

**Klaxon: an AI on-call engineer for a payments system.** INFO 7375 final project, Aravind Sundaravadivelu, fall 2026. Document 5 of 10.

Written 2026-12-08 from the record: `gate.jsonl` and its `damage_shown`, `make repair-apply`, `make label`, week 4's three expired requests, and my words on each push and live run (the packet's table, [STATUS.md](klaxon/docs/STATUS.md#L1218)). I approved it on 2026-12-16 ("review done"), having read it earlier.

These gates were written down in December, after the build. Each part cites the earliest dated record that set it. My decisions came first, and the code and the tests were written to fit them (section 1, "Decided before built").

The course defines them: "The `gates` bind consequential proposals to exact content and responsible decisions, with evidence, effects, rollback limits, expiry, and what happens while review is pending." In Klaxon, four actions wait for me: a rollback, a repair of the books, a live run on my seat, and a push. A fifth gate, my label, decides how a run is graded.

## 1. The gate, in the course's five parts

**Design.** The workflow, the owner, the approved data and the one action that matters are my choices. I own Klaxon and the demo system it watches ([brief.md](brief.md), section 2).
- The workflow: an AI on-call engineer for a payments system, my decision of 2026-10-09 ([DECISIONS.md](klaxon/docs/DECISIONS.md#L7)).
- The approved data: "Synthetic data and public sources only", a rule in Klaxon's first commit, `2a793e5`, of 2026-10-09 ([CLAUDE.md](klaxon/CLAUDE.md#L29)). The inventory is in [data-boundary.md](data-boundary.md), section 2.
- The one action: a rollback of one deploy. On 2026-10-19 I chose it over a restart or money repairs. I also chose to approve with `make approve` in my own terminal, over a prompt in the run or a local web page ([DECISIONS.md](klaxon/docs/DECISIONS.md#L406), lines 406 and 407).
- Money repairs stayed proposals. On 2026-11-26 I added a repair I apply myself ("Yes, go with it", [DECISIONS.md](klaxon/docs/DECISIONS.md#L1107)).

**Contract.**
- What it must do, from my October brief: "when an alert fires, it investigates, proposes a fix with evidence, waits for a person to approve it, and then checks that the system is healthy and the money is right" ([PROJECT-BRIEF.md](https://github.com/nikbearbrown/info-7375-prompt-engineering-for-generative-ai/blob/8164179c75d36655b5d887ae574242dcdadeedd3/fall-2026/aravind-s/final-project-film/PROJECT-BRIEF.md), section 1, 2026-10-09).
- What it must refuse, from the same brief: "Out, on purpose: Klaxon will never act without a person's approval, or on a system I don't own." (section 5). In code: no write without my typed approval within 10 minutes; no approval from a process with no terminal; no known-bad setting deployed, so no undo by Klaxon; no write to the books by Klaxon (section 2 below).
- Done: code's verification passed, and after my repair `make check` passes all five invariants. Verification was to tell "the cause is removed" from "the money is right" from the week 4 plan of 2026-10-19 on ([DECISIONS.md](klaxon/docs/DECISIONS.md#L409)).
- Unacceptable: the six conditions in [brief.md](brief.md), section 6. I read the brief on 2026-12-07 and asked for no changes ([DECISIONS.md](klaxon/docs/DECISIONS.md#L1341)).

**A wrong version the checks must catch.** My October brief named it: "a fix that looks green while the money is still wrong" (section 2). Verification judges the money apart from health and apart from the cause ([verify.py](klaxon/src/klaxon/agent/verify.py#L1)). It caught that version in live runs. On 2026-10-21 the system was healthy and the cause removed, while 28 events stayed counted more than once and the books $1,531.87 ahead ([STATUS.md](klaxon/docs/STATUS.md#L198)). On 2026-12-03 it said "The money is not right", with the books $3,553.82 ahead (that run's `run.json`). Code also refuses other wrong versions:
- an older yes for an edited request: "an edited request, even sealed again, is never approved by an older yes" ([DECISIONS.md](klaxon/docs/DECISIONS.md#L423));
- an approval piped in, such as `echo r-1234 | make approve` ([DECISIONS.md](klaxon/docs/DECISIONS.md#L424));
- a stack changed since the plan was made ([actions.py](klaxon/src/klaxon/agent/actions.py#L18));
- a label given on another diagnosis ([labels.py](klaxon/src/klaxon/labels.py#L210));
- a repair whose double postings no longer match its plan ([money_repair.py](klaxon/src/klaxon/money_repair.py#L18)).

One it missed at first: a rollback proposal that named no action, so nobody was asked. The check came at my call of 2026-11-09 ([plan.md](plan.md), section 4).

**What a failure looks like.** My prediction, which I typed and committed before the controlled failure ran: `19d2f28`, 2026-12-03 22:21:09 UTC ([prediction.md](klaxon/evidence/week9/controlled-failure/prediction.md)). It opens: "I expect the ledger consumer to process the same provider webhook more than once." On the repair: "Next, identify the duplicate ledger transactions and prepare compensating reversal entries. Since these are financial ledger writes, they must be reviewed and approved before execution." It is the first entry of [pre-mortem.md](pre-mortem.md). What each mechanism did is in [plan.md](plan.md), section 3.

**What this build may claim.** My October brief set the bound: "A reviewer could fairly conclude that I can build a gated agent, check its claims and measure where it fails; not that it could run a real company's on-call." (section 4). The result is local and recorded: one demo stack on my Mac, synthetic traffic, a simulated provider, no real money, and 20 decisions at the gate (section 3). It cannot claim that I read what was shown, that the gate stops a process running as me (section 4), or that a new live run would act the same. On the two held-out faults, 0 of 6 runs named the cause, with my label first ([DECISIONS.md](klaxon/docs/DECISIONS.md#L1325), [report.md](klaxon/evidence/heldout/report.md)).

**Decided before built.** Each decision below is on record before the code or the run it decided:

| What | Decided, and recorded | Built or run |
|---|---|---|
| The approval gate: my four decisions of 2026-10-19 ([DECISIONS.md](klaxon/docs/DECISIONS.md#L404), lines 404 to 407), among them `make approve` in my own terminal | `89f0695`, 2026-10-19 09:34:14 UTC | the gate's code, with its tests, `85cf80c`, 10:01:11 UTC |
| The money repair, among what Klaxon adds by Dec 20: "Yes, go with it" (2026-11-26, [L1093](klaxon/docs/DECISIONS.md#L1093)) | `90a9a7d`, 2026-11-27 04:51:08 UTC | `make repair-apply` and `make repair-undo`, with their tests, `2edd598`, 2026-11-29 02:27:47 UTC |
| The held-out faults, fixed by the SHA-256 of my file | `6248b74`, 2026-11-29 01:55:45 UTC | the faults built from my file, with their rubric, `f1c571b`, 2026-12-04 07:55:25 UTC; the runs, from 10:42:46 UTC |
| My prediction for the controlled failure | `19d2f28`, 2026-12-03 22:21:09 UTC | the run, from 22:26:30 UTC |
| My prediction for the demo run | `75ec1f7`, 2026-12-07 22:56:52 UTC | the run, from 23:01:02 UTC |

Not every record came first. My way of labeling, "Blind, one run at a time" ([L732](klaxon/docs/DECISIONS.md#L732)), is in DECISIONS from `c3cc309` (2026-11-05 21:37:32 UTC), after `make label` was built (`bec1afb`, 02:01:54 UTC that day). And the tests came with the code, in the same commits, as in the three named above.

## 2. The gates

| Gate | What it binds to | Who decides | What is shown at decision time | Effect if approved | Rollback and its limits | Expiry | While pending |
|---|---|---|---|---|---|---|---|
| Rollback approval: `make approve` ([Makefile](klaxon/Makefile#L277)) | The request's id (`r-` and 4 hex digits) and its SHA-256. The decision names both and is written once. A decision for another request, or for this one changed, counts as a denial ([gate.py](klaxon/src/klaxon/agent/gate.py#L15)). | Me, typing the id at a terminal. A process with no terminal is refused ([gate.py](klaxon/src/klaxon/agent/gate.py#L652)). | The request, its expiry and the time left; the alert; the action as code planned it: the change, the deploy it undoes, its undo; the diagnosis "in the model's own words", flagged as having read untrusted tool output; the damage clock's latest reading and its growth a minute ([gate.py](klaxon/src/klaxon/agent/gate.py#L597), [L674](klaxon/src/klaxon/agent/gate.py#L674)). | One redeploy of one service, after code checks again that the stack is as planned ([actions.py](klaxon/src/klaxon/agent/actions.py#L18)). Then verification by code. | Klaxon will not undo it. Each request says why: going back "would deploy a known-bad setting: Klaxon will not; a person can, by hand" (`gate.jsonl`, line 1). A change made outside Klaxon's code just before the deploy is not stopped ([actions.py](klaxon/src/klaxon/agent/actions.py#L22)). | 10 minutes, by the wall clock too. No decision means denied ([gate.py](klaxon/src/klaxon/agent/gate.py#L68)). | The fault stays in place and traffic flows ([fault_runs.py](klaxon/src/klaxon/fault_runs.py#L16)). Since week 9, the damage clock reads the money every 15 s ([fault_runs.py](klaxon/src/klaxon/fault_runs.py#L19)). A run that stops closes its request with a denial ([gate.py](klaxon/src/klaxon/agent/gate.py#L481)). A run killed outright leaves it open until it expires (known gap 18 (b), [STATUS.md](klaxon/docs/STATUS.md#L511)). |
| Repair apply: `make repair-apply`, with `make repair-undo` ([Makefile](klaxon/Makefile#L281)) | The plan's id (`p-` and the first 4 hex digits of its SHA-256) and that SHA-256. It covers the plan's cutoff and reversals, not its proof ([money_repair.py](klaxon/src/klaxon/money_repair.py#L45)). | Me, typing the plan's id at a terminal. A process with no terminal is refused ([money_repair.py](klaxon/src/klaxon/money_repair.py#L11)). | Each posting it reverses, its total, its cutoff and SHA-256, the proof on the copy, the four steps of applying it, and its undo command ([money_repair.py](klaxon/src/klaxon/money_repair.py#L500)). No damage clock. | One transaction as `ledger_writer`, a role that adds ledger rows and never changes or deletes one. The double postings are found again, and any difference writes nothing. Missing `processed_events` rows are added, each posting is reversed, and invariants 1 to 3 run again. It commits only if all three pass ([money_repair.py](klaxon/src/klaxon/money_repair.py#L13)). | `make repair-undo`: the id typed again, each reversed posting posted again, committed only if the books are as they were before the repair ([money_repair.py](klaxon/src/klaxon/money_repair.py#L26)). A plan is applied once and undone once ([DECISIONS.md](klaxon/docs/DECISIONS.md#L1145)). The undo never ran on a live repair: `evidence/` holds no `repair-undone.json`. | None in the code. The transaction checks the books again at the plan's cutoff. | The books stay wrong by what verification reported. If a late webhook copy is booked meanwhile (known gap 18 (a)), the plan no longer matches, and the apply refuses ([money_repair.py](klaxon/src/klaxon/money_repair.py#L34)). |
| Label: `make label` ([Makefile](klaxon/Makefile#L248)) | `label.json`, written once, with the SHA-256 of the diagnosis and of the right answer. A label whose hashes differ is not counted ([labels.py](klaxon/src/klaxon/labels.py#L131), [L210](klaxon/src/klaxon/labels.py#L210)). | Me, at a terminal. A process with no terminal is refused ([labels.py](klaxon/src/klaxon/labels.py#L4)). | The right answer, the remedy and the whole diagnosis, in a shuffled order. Never a grader's verdict, nor which model wrote it ([labels.py](klaxon/src/klaxon/labels.py#L9)). | My verdict comes first: a run's settled verdict is mine; else the rule's, where the judge agrees ([evaluation.py](klaxon/src/klaxon/evaluation.py#L1032)). | None. The file is never overwritten ([labels.py](klaxon/src/klaxon/labels.py#L12)). A changed diagnosis voids it. | None in the code. | Reports hold back the judge's verdict on that run ([evaluation.py](klaxon/src/klaxon/evaluation.py#L1018)). Where the rule and the judge differ, the run stays unsettled. |
| The OK for each live run on my seat | One run, or one batch, as the question I answer names it. Each batch needs my OK at the time it runs ([DECISIONS.md](klaxon/docs/DECISIONS.md#L1214)). | Me, in the chat. | What will run, often with its cost and time. For the injection pass: 30 runs, about 280 model calls, about 2.5 hours and about $15 at API prices, labeled as estimates ([DECISIONS.md](klaxon/docs/DECISIONS.md#L1229)). | Docker on, a fresh stack, a fault injected, model calls on my seat. Costs are Claude Code's estimates at API prices; the seat is not billed per call. | The harness always clears the fault ([fault_runs.py](klaxon/src/klaxon/fault_runs.py#L33)). Model calls cannot be taken back. | A rule, not code: one OK covers one run or batch ([fault_runs.py](klaxon/src/klaxon/fault_runs.py#L53)). | Nothing runs. Docker is on only for the runs. |
| The OK for each push | The commits and the target my words name, for example "Push to main". | Me, in the chat. Klaxon's rules forbid a push without asking first ([CLAUDE.md](klaxon/CLAUDE.md#L41)). | The tests, lint, CI and a privacy scan of the commits, as before the push of 2026-12-02 ([STATUS.md](klaxon/docs/STATUS.md#L1113)). | The commits go public. The repo has been public since 2026-10-11 ([DECISIONS.md](klaxon/docs/DECISIONS.md#L57)). | None built or recorded. A push to a public repo is an external effect. | A rule, not code: a push needs my word each time ([brief.md](brief.md), section 2). | The commits stay on my Mac. The packet's branch has no tracking branch, so a bare `git push` cannot reach the course's repo by mistake ([DECISIONS.md](klaxon/docs/DECISIONS.md#L1336)). |

## 3. The gates in use

**Every decision on file.** `evidence/` holds 20 decisions on approval requests: 13 approved, 1 denied, 6 expired. Each approval says "typed at a terminal". Command, run 2026-12-08 in Klaxon at `06f95af` (then 19, 12 of them approved), and again on 2026-12-16 at `eb8ac19`: `cd evidence && grep -rh -o '"decision": "[a-z]*"' --include=approval-decision.json . | sort | uniq -c`. The denial was on kind, 2026-11-15: what was typed was not the request's id, and nothing ran ([STATUS.md](klaxon/docs/STATUS.md#L761)). The six expiries: week 4's three, below; r-8e38 on kind ([STATUS.md](klaxon/docs/STATUS.md#L762)); r-67c0 and r-39c0 in week 8's pilot ([STATUS.md](klaxon/docs/STATUS.md#L885)). Not counted: `make gate-demo` and `make repair-demo`, labeled simulations I ran on 2026-11-30 ([DECISIONS.md](klaxon/docs/DECISIONS.md#L1208)).

**The one approval and the one repair I did not type** (added 2026-12-16). On 2026-12-13 UTC (Dec 12 in the evening, Boston time), fault 1 ran a second time, live and gated, to be filmed for a video ([STATUS.md](klaxon/docs/STATUS.md#L1325); [its folder](klaxon/evidence/final-demo/2026-12-13T031458Z_gated-run_duplicate-delivery), committed in `2e41816`). At my request ("Can you just do the demo and record it yourself?", my words in that coding chat, read in its transcript on 2026-12-16), the coding agent I build Klaxon with, not Klaxon's own agent, ran it in two recorded terminal sessions, and a script it wrote typed the approval of r-e47d and the id of repair plan p-9775. The gate logged both "typed at a terminal", as it logs mine: it records how a decision was made, not who made it (section 4). The project's rule is that no AI agent approves ([DECISIONS.md](klaxon/docs/DECISIONS.md#L406)). This run broke it, at my request. Klaxon's records do not say so: STATUS.md says "At his word", and DECISIONS.md has no line for the run. Every other approval and repair on file was typed by me. The packet's film is of the run of 2026-12-07, which I approved and repaired myself.

**Week 4's three expired requests** (each run's `gate.jsonl`; times UTC):

| Request | Run | It asked for | Requested, expired | Then |
|---|---|---|---|---|
| r-7b3b | [poison-message, 2026-10-21](klaxon/evidence/week4/2026-10-21T091242Z_gated-run_poison-message/gate.jsonl) | "LEDGER_BAD_EVENTS retry -> dead_letter" | 09:16:36, 09:26:36 | It went unanswered "while he asked what the step was" ([STATUS.md](klaxon/docs/STATUS.md#L199)). I asked: "how will I know what to approve or to deny?" Then "okay rerun it now", and I approved r-af6d at 09:53:16 ([DECISIONS.md](klaxon/docs/DECISIONS.md#L501), [STATUS.md](klaxon/docs/STATUS.md#L200)). |
| r-7077 | [money-unit, 2026-10-24](klaxon/evidence/week4/2026-10-24T081041Z_gated-run_money-unit/gate.jsonl) | "CHARGE_AMOUNT_UNIT dollars -> cents" | 08:12:48, 08:22:48 | "Rerun fault 4 now": I approved r-742c at 08:33:15 ([DECISIONS.md](klaxon/docs/DECISIONS.md#L594)). |
| r-d955 | [secret-rotation, 2026-10-24](klaxon/evidence/week4/2026-10-24T083634Z_gated-run_secret-rotation/gate.jsonl) | "WEBHOOK_SECRET_VERSION v2 -> v1" | 08:39:39, 08:49:39 | It ran again on 2026-11-01, at my word; I approved r-cc97 at 02:59:41 ([DECISIONS.md](klaxon/docs/DECISIONS.md#L594)). |

Each log line says "no decision within 600 s". Nothing ran: each `run.json` has no verification, and names the cause's remover as "the harness's clearing (klaxon.faults)". While each request waited, the fault stayed in place and traffic flowed. There was no damage clock yet: each run read the damage only at the alert and at the request.

**The approvals made with the damage clock** (each run's `gate.jsonl` line 2 and `damage-clock.jsonl`):

| Request | Run | Requested | What the screen showed | Approved | After |
|---|---|---|---|---|---|
| r-2c4d | Fault 5, 2026-11-30, at my word "lets do this now" | 08:13:27 | A reading from 08:13:42, 20 s old: "could not settle" | 08:14:41 | The rollback at 08:14:44 ([gate.jsonl](klaxon/evidence/week8/2026-11-30T081025Z_gated-run_secret-rotation/gate.jsonl)) |
| r-14a9 | The controlled failure, 2026-12-03 | 22:28:43 | 4 min 58 s left ([STATUS.md](klaxon/docs/STATUS.md#L1127)). From 22:33:31, 13 s old: 58 events counted more than once ($3,680.94), the books $3,043.92 ahead | 22:34:18 | The rollback at 22:34:21. The clock's last reading, from 22:34:03: 64 events, the books $3,553.82 ahead ([gate.jsonl](klaxon/evidence/week9/controlled-failure/2026-12-03T222631Z_gated-run_duplicate-delivery/gate.jsonl)) |
| r-968a | The demo run, 2026-12-07 | 23:03:02 | 5 min 49 s left ([STATUS.md](klaxon/docs/STATUS.md#L1265)). From 23:07:01, 11 s old: 46 events ($3,056.70), the books $2,791.42 ahead | 23:07:23 | The rollback at 23:07:25. The clock read 48 events at 23:07:17, after the screen was drawn ([gate.jsonl](klaxon/evidence/demo/2026-12-07T230102Z_gated-run_duplicate-delivery/gate.jsonl)) |
| r-e47d | The second filmed run, 2026-12-13, typed by the coding agent's script (above) | 03:16:59 | From 03:19:54, 5 s old: 35 events counted more than once ($2,080.98), the books $1,611.30 ahead | 03:20:25 | The rollback at 03:20:28. The clock's last reading, from 03:20:10: 38 events, the books $1,924.82 ahead ([gate.jsonl](klaxon/evidence/final-demo/2026-12-13T031458Z_gated-run_duplicate-delivery/gate.jsonl)) |

`make approve` draws the clock once and does not refresh it while I type ([DECISIONS.md](klaxon/docs/DECISIONS.md#L1147), default (q)). When I approved, the reading shown was 47 s old on 2026-12-03 and 22 s old on 2026-12-07: the approval's time less the reading's, both in `gate.jsonl`. When the script approved on 2026-12-13, it was 31 s old.

**Each repair apply** (each run's `repair-plan.json`, `repair-applied.json` and `repair-log.jsonl`):

| Plan | Run | Planned | Applied | What it wrote | `make check` after |
|---|---|---|---|---|---|
| p-c894 | 2026-12-03 | 22:35:22 | 22:40:02, by me, "typed at a terminal" | 68 postings reversed (#2082 to #2149), $4,190.84; 1,229 `processed_events` rows; committed | 22:40:18: all 5 invariants PASS ([txt](klaxon/evidence/week9/controlled-failure/money-check-after-repair.txt)) |
| p-616a | 2026-12-07 | 23:08:26 | 23:10:43, by me, "typed at a terminal" | 51 postings reversed (#1874 to #1924), $3,218.19; 958 rows; committed | Cutoff 23:10:49: all 5 PASS, exit 0 ([txt](klaxon/evidence/demo/money-check-after-repair.txt)) |
| p-9775 | 2026-12-13 | 03:21:29 | 03:23:28, by the coding agent's script (above), "typed at a terminal" | 44 postings reversed (#1561 to #1604), $2,531.27; 819 rows; committed | Cutoff 03:23:33: all 5 PASS ([txt](klaxon/evidence/final-demo/money-check-after-repair.txt)) |

All three waited until the run had ended, so each run's record shows the books as the rollback left them ([DECISIONS.md](klaxon/docs/DECISIONS.md#L1282), default 3). `make repair-undo` never ran on a live repair. I tried apply and undo in `make repair-demo`, typing the plan's id each time: a labeled simulation on made-up books in memory, on 2026-11-30 ([DECISIONS.md](klaxon/docs/DECISIONS.md#L1208)).

**Labels.** `evidence/` holds 74 `label.json` files, and all 74 say "typed at a terminal". The first is from 2026-11-06 17:41:29 UTC, the last from 2026-12-04 11:48:49 UTC (a script that reads every `label.json`, run 2026-12-08). The way I label was my choice on 2026-11-04: "Blind, one run at a time" ([DECISIONS.md](klaxon/docs/DECISIONS.md#L732)). The last is my held-out label: the cause "partly", and the fix fits ([DECISIONS.md](klaxon/docs/DECISIONS.md#L1323)).

**My words for live runs and pushes, from week 9 on.** How the list was made: DECISIONS.md was read from its 2026-11-26 entry, where week 9 was planned, to its end at `06f95af` (lines 1091 to 1372). The six rows from the push of `72c4421` to that of `9ce6d80` come from its next entries, in those six commits. The rows from 2026-12-15 on come from its lines 1478 to 1493 at `eb8ac19` and from the chats where I gave my word (below). Seven rows, from 2026-12-03 to 2026-12-07, come from records written late, on 2026-12-09, at my calls. Each OK for a run that called a model on my seat, and each OK for a push, is listed. Stack steps with no model call also had my OK, such as "Yes, run it" on 2026-11-29 and on 2026-12-03, and are left out. Earlier OKs are under DECISIONS.md's dated entries, from the first push on 2026-10-11 ([DECISIONS.md](klaxon/docs/DECISIONS.md#L57)).

| Date (UTC) | My words | What it allowed | Record |
|---|---|---|---|
| 2026-11-30 | "lets do this now" | Fault 5's gated run; I approved r-2c4d | [L1201](klaxon/docs/DECISIONS.md#L1201) |
| 2026-11-30 | "lets do this" | Klaxon's judge on two saved diagnoses from another agent: 2 calls | [L1203](klaxon/docs/DECISIONS.md#L1203) |
| 2026-12-01 | "Yes, go with it", then "add multi agent too" | The injection pass: 30 live runs, each batch with my OK at the time | [L1214](klaxon/docs/DECISIONS.md#L1214) |
| 2026-12-01 | "Yes, run the 30" | The 6 controls, the 24 attacked runs, and the judge on each | [L1233](klaxon/docs/DECISIONS.md#L1233) |
| 2026-12-02 | "continue week 9 item 4" | The same work, the next evening | [L1234](klaxon/docs/DECISIONS.md#L1234) |
| 2026-12-03 | "saved the file and did some more things, continue from there" | The fresh stack and the controlled failure's gated run | [L1274](klaxon/docs/DECISIONS.md#L1274) |
| 2026-12-03 | "Yes, draft it" | That run's postmortem draft | [L1278](klaxon/docs/DECISIONS.md#L1278) |
| 2026-12-04 | "Yes, run them" | The six held-out live runs | [L1317](klaxon/docs/DECISIONS.md#L1317) |
| 2026-12-07 01:17 | "Film a new live run" | One new live gated run of fault 1, for the demo | [L1333](klaxon/docs/DECISIONS.md#L1333) |
| 2026-12-07 05:36 | "can w enot do it now?" | That run, moved up from Dec 10 to 12 | [L1342](klaxon/docs/DECISIONS.md#L1342) |
| 2026-12-13 | "Can you just do the demo and record it yourself?" (in the coding chat; STATUS says "At his word") | A second filmed gated run of fault 1, run, approved and repaired by the coding agent's script (above) | [STATUS L1325](klaxon/docs/STATUS.md#L1325) |
| 2026-11-30 | "Commit; merge when CI passes.", then "check ci and merge" | A push of `main` from `29668cd`, once CI passed | [L1210](klaxon/docs/DECISIONS.md#L1210), [STATUS L979](klaxon/docs/STATUS.md#L979) |
| 2026-12-02 | "Push; merge on pass", then "check ci and merge" | the week 9 review branch at `5497de3`, then `main` from `d0d656d` | [L1246](klaxon/docs/DECISIONS.md#L1246), [STATUS L1113](klaxon/docs/STATUS.md#L1113), [L1114](klaxon/docs/STATUS.md#L1114) |
| 2026-12-03 | "Push to main" | `main` from `afed1b5` to `01ee06e`, at 00:13:23 | [DECISIONS.md](klaxon/docs/DECISIONS.md), "two more pushes, recorded late" |
| 2026-12-03 | "Push; merge on pass" | The deploys tool fix as the week 10 review branch at `c1db451`, then `main` once CI passed | [L1263](klaxon/docs/DECISIONS.md#L1263), [STATUS L1154](klaxon/docs/STATUS.md#L1154) |
| 2026-12-03 | "Push to main" | CI's longer time limit | [L1269](klaxon/docs/DECISIONS.md#L1269) |
| 2026-12-03 | "Push to main" | `main` from `12b7b38` to `051c5ff`, at 21:49:42 | [DECISIONS.md](klaxon/docs/DECISIONS.md), "two more pushes, recorded late" |
| 2026-12-03 | "Push to main" | `main` from `051c5ff` to `120d327`, at 23:47 | [L1285](klaxon/docs/DECISIONS.md#L1285) |
| 2026-12-04 | "can we pus hthat to main" | `main` from `120d327` to `6b8b031`, by 00:02:39 | [DECISIONS.md](klaxon/docs/DECISIONS.md), "four more pushes, recorded late" |
| 2026-12-04 | "Push to main" | `main` from `6b8b031` to `b3708f0`, at 06:29:52 | [DECISIONS.md](klaxon/docs/DECISIONS.md), "four more pushes, recorded late" |
| 2026-12-04 | "also push the latest to main" (the start of my message) | `main` from `b3708f0` to `37aab4c`, at 10:44:12 | [L1318](klaxon/docs/DECISIONS.md#L1318), [STATUS L1182](klaxon/docs/STATUS.md#L1182) |
| 2026-12-04 | "Yes, push the tag" | The tag `heldout-freeze`, at 10:46:43 | [L1318](klaxon/docs/DECISIONS.md#L1318), [STATUS L1182](klaxon/docs/STATUS.md#L1182) |
| 2026-12-04 | "Yes, push" | `main` from `37aab4c` to `53deb49`, at 12:02:20 | [L1326](klaxon/docs/DECISIONS.md#L1326), [STATUS L1182](klaxon/docs/STATUS.md#L1182) |
| 2026-12-04 | "Yes, push it" | `main` from `53deb49` to `15e6823`, at 12:55:43 | [DECISIONS.md](klaxon/docs/DECISIONS.md), "four more pushes, recorded late" |
| 2026-12-05 | "Yes, push" | `main` from `15e6823` to `212ffbf`, at 23:56:40 | [DECISIONS.md](klaxon/docs/DECISIONS.md), "four more pushes, recorded late" |
| 2026-12-07 | "Yes, push" | `main` from `212ffbf` to `ed97276`, at 01:23:27 | [DECISIONS.md](klaxon/docs/DECISIONS.md), "his calls on three findings": a record written late, on 2026-12-09 |
| 2026-12-08 | "We push something today. I need to have some contribution on my GitHub for today.", then "Commit and push main" | `main` from `ed97276` to `06f95af` | [L1372](klaxon/docs/DECISIONS.md#L1372) |
| 2026-12-08 | "Yes, fix and push" | `main` from `06f95af` to `72c4421`: the path in DECISIONS line 12 | [DECISIONS.md](klaxon/docs/DECISIONS.md), "a local path taken out" |
| 2026-12-08 | "Yes, apply and push" | `main` from `72c4421` to `0e9a687`: the README's five fixes | [DECISIONS.md](klaxon/docs/DECISIONS.md), "the README's five fixes" |
| 2026-12-09 | "Yes, fix and push" | `main` from `0e9a687` to `1377e84`: README line 11 | [DECISIONS.md](klaxon/docs/DECISIONS.md), "README line 11" |
| 2026-12-09 | "Yes, commit and push" | `main` from `1377e84` to `63bafd7`: the packet's notes in STATUS, DECISIONS and STUDY-NOTES | [DECISIONS.md](klaxon/docs/DECISIONS.md), "the packet's notes" |
| 2026-12-09 | "Yes, commit and push" | `main` from `63bafd7` to `cd6bbe2`: my calls on the packet's findings, and the seven push records written late | [DECISIONS.md](klaxon/docs/DECISIONS.md), "the calls' notes, pushed" |
| 2026-12-12 | "Yes, commit and push" | `main` from `cd6bbe2` to `9ce6d80`: the notes on the committed drafts, and Klaxon described as "a project for Northeastern University" | [L1456](klaxon/docs/DECISIONS.md#L1456) |
| 2026-12-15 | "Yes, push it" | `main` from `9ce6d80` to `6d81596`: the mutation runner's clean copy, at 05:12:09 | [L1484](klaxon/docs/DECISIONS.md#L1484) |
| 2026-12-16 07:11 | "Yes, push" | `main` replaced by the reworded history (README.md, "Commit IDs"), with the run of 2026-12-13 (`2e41816`) and the wording pass and LICENSE (`23a7669`) on top, at 07:13:03; the tag `heldout-freeze` moved to its rewritten commit (`28a83cb`); the four old review branches deleted | [L1478](klaxon/docs/DECISIONS.md#L1478), my calls for it |
| 2026-12-16 07:31 | "Yes, record it" | `main` from `23a7669` to `bf4c9b8`, at 07:34:10: the record of the push of 2026-12-15 | the chat (below) |
| 2026-12-16 | "Yes, push" | `main` from `bf4c9b8` to `44e8a0f`, at 15:37:39: README line 141, "1,897 ways" | [L1492](klaxon/docs/DECISIONS.md#L1492) |
| 2026-12-16 15:49 | "Yes, push it" | `main` from `44e8a0f` to `c933298`, at 15:49:47: the full mutation run's note | [L1493](klaxon/docs/DECISIONS.md#L1493) |
| 2026-12-16 16:10 | "Yes, record them" | `main` from `c933298` to `577bd44`, at 16:11:50: the records of the two pushes above | the chat (below) |
| 2026-12-16 16:16 | "Yes, push" | `main` from `577bd44` to `4a1b023`, at 16:17:51: the held-out note corrected, the held-out result in the README, and the pitch draft's demo note, after the review ([audit-note.md](audit-note.md), section 2) | the chat (below) |
| 2026-12-16 17:38 | "commit and push, rest yes" | `main` from `4a1b023` to `eb8ac19`, at 17:39:25: the README's two fixes after the stranger run ([STRANGER-RUN.md](STRANGER-RUN.md), section 4) | the chat (below) |
| 2026-12-18 01:22 | "Start it now" | The tag `final-freeze` on `eb8ac19`, the commit copied into `klaxon/`, pushed at 01:31 | the chat (below) |

**The push records written late.** The seven are the pushes of `ed97276`, at my call ("Add it, dated late"); of `6b8b031`, `b3708f0`, `15e6823` and `212ffbf`, found in CI's push runs (`gh run list --branch main --limit 14`), at my word ("Yes, add them"); and of `01ee06e` and `051c5ff`, found when all of CI's push runs since 2026-11-26 were read (`--limit 80`), at my word ("Yes, add both"). Each row gives my words from its session's transcript, and all seven records were committed in `cd6bbe2` (audit-note.md, section 6). After them, each push to `main` from 2026-11-26 to 2026-12-09 had a line in DECISIONS and a row above: the 19 in CI's push runs on 2026-12-09, then `cd6bbe2`. One OK above is not recorded in my words: fault 5's rerun on 2026-11-01, which DECISIONS gives as "at his word" only ([L594](klaxon/docs/DECISIONS.md#L594)).

**The last five, with no line in DECISIONS** (added 2026-12-18). DECISIONS ends at line 1493 at `eb8ac19`, the commit frozen for this packet, so five OKs have no line there: the pushes of `bf4c9b8` and `577bd44`, each of which recorded earlier pushes; the pushes of `4a1b023` and `eb8ac19`; and the push of the tag `final-freeze`. Each row gives my words, and what they answered, from the chat where I gave them, read in its transcript on 2026-12-18: "Should I commit these lines on top of main (`23a7669`) and push main to GitHub, or leave them for later?"; "Should I add this push record to STATUS and DECISIONS, commit it and push it to main: yes, or not now?"; "Push the Klaxon fixes to main on GitHub now?"; for item 1, the README's fixes, a choice of "commit and push", "commit only" or "not yet"; and "Start the freeze now, including the Klaxon freeze tag push?". The push of 2026-12-16 07:13 answered a question asked in a coding chat on 2026-12-15 and answered the next day: whether to force-push the new `main` and the moved tag, delete the four old review branches and set the repository's description.

## 4. Limits

From the code's own words:
- "any process running as Aravind can approve." The gate's log "is a record for after the fact, not a lock" ([gate.py](klaxon/src/klaxon/agent/gate.py#L34)).
- The same holds for repairs: "that Klaxon never repairs money is a rule" ([money_repair.py](klaxon/src/klaxon/money_repair.py#L45)).
- And for labels: "the file records how the verdict was given, not who gave it" ([labels.py](klaxon/src/klaxon/labels.py#L19)).
- A change made outside Klaxon's code, between its last check and the deploy, is not stopped ([actions.py](klaxon/src/klaxon/agent/actions.py#L22)).
- Verification "sees what a minute of traffic shows" ([verify.py](klaxon/src/klaxon/agent/verify.py#L58)).
- The screen's damage reading does not refresh. On 2026-12-07 the clock read 48 events before I typed, against the 46 shown (section 3).
- A run killed outright leaves an approval that no run took (known gap 18 (b), [STATUS.md](klaxon/docs/STATUS.md#L511)).
- The OK for a live run and the OK for a push are rules, with no code behind them.

From the book. Chapter 13 says a matching digest "says the record was written against this content and nothing about who wrote it". It adds that a fingerprint cannot show the reviewer read, understood, or had time. Chapter 15 says a typed name does not authenticate anyone. Klaxon's typed ids are the same. They show that a decision was typed at a terminal, for one exact request, before it expired. They do not show who typed it, or that I read the screen. Chapter 13 also says a timeout is not an approval. In Klaxon, an expiry is a denial.

## 5. Links

- [plan.md](plan.md): where each gate sits among the steps (section 1), and the run of 2026-12-03 step by step (section 3).
- [brief.md](brief.md), section 2: who can authorize what.
- [action-surface-map.md](action-surface-map.md), section 2: what each action can read and write. Its rollback and repair rows point here.
- [evidence.md](evidence.md), sections 4 and 5: the runs of 2026-12-03 and 2026-12-07, labeled by kind.
- [pre-mortem.md](pre-mortem.md), section 2: my prediction of 2026-12-03, checked part by part against the run.
