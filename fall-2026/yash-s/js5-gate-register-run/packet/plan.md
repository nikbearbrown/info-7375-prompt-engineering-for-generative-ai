# Plan — Job-Search Agent 5

*Packet document 4 of 10 (Chapter 15). Written before the gate is built. It reuses JS4's reviewed plan for the run itself ([JS4 PLAN.md](../../js4-plan-evidence-memory/PLAN.md), §2–§6 and §10 entry A) and adds the gate and the supervised run. Drafted by Claude Code on 2026-12-10.*

**Labels used in every output:**
- **LIVE:** the fresh JS5 run;
- **HISTORICAL:** observed in JS4, with its evidence file;
- **SYNTHETIC:** constructed for a test or demonstration.

## Steps

Each step produces evidence, and each says what it needs from earlier steps.

| Step | What it does | Needs | Produces (evidence) | Who |
|---|---|---|---|---|
| **G0** | Commit-order check: FRICTIONAL predictions (`66c5656b`), then APPROVAL.md (`7591cb64`), then this packet's six pre-run documents and REGISTER.md, all committed **before** any gate code | — | `git log` showing the order | Me (commits) |
| **G1** | Build the proposal step, the gate (P1–P7), `approve.py`, the tests and the planted wrong versions | G0 | Code, tests, `wrong_versions.py` output | Claude Code; reviewed by me |
| **G2** | Evaluation set: I label each case's expected outcome in `evaluation/expected.csv` and **commit it before the agent runs on it** | G1 | `expected.csv` and its commit | **Me** (labels) |
| **G3** | Controlled-failure prediction: I choose one failure from [pre-mortem.md](pre-mortem.md) and write what I expect and which independent check should catch it. **Committed before the trigger** | G1 | The prediction and its commit | **Me** |
| **G4** | Preflight: memory is consistent (as JS4's Day 2 preflight), the pause state reads as **not paused** (`config/PAUSED` is absent and the state is readable; if the file exists or the state cannot be read, the run stops, fail-closed), and the date and time are recorded | G1 | A preflight record | Claude Code, run on my approval |
| **G5** | **The fresh LIVE run:** JS4's `run_day.py` with a new run ID and seed; both boards; at most 14 requests; then **S12 must pass** | G4, **my approval of the live run** | `runs/<id>/`, `checks/<id>/checks.json` | Claude Code, run on my approval |
| **G6** | **The proposal:** JS3 v1.2 decisions over **all** postings listed in G5; skip, escalate and defer rules; batches of 10; fingerprint ([APPROVAL.md §1–§5](../APPROVAL.md)) | G5 passed | `proposals/<id>.json` with counts | The agent |
| **G7** | Evaluation run: the agent's outcomes compared with my committed labels; the skip rate; every disagreement listed | G2, G6 | `evaluation/results.*` | The agent; I read the disagreements |
| **G8** | **My review of batch 1** (at most 10 items): approve, refuse, defer or escalate each, through `approve.py` | G6 | `approvals/<id>.1.json` | **Me** |
| **G9** | Apply: the gate checks P1–P7, including the P7 liveness check (at most 14 requests), and adds only items that pass | G8 | `shortlist/approved.v1.json`, `shortlist/log.jsonl` | The gate |
| **G10** | **Trigger the controlled failure** on a copy, labeled SYNTHETIC unless it is live by nature. Show the independent check catching it, then **my reviewed recovery** | G3 committed, G9 | Its evidence folder, plus the recovery record I review | Claude Code triggers it; **I** review the recovery |
| **G11** | Claim-to-evidence graph: every claim in the final report points to the record that supports it; unsupported claims are marked; **one orphan claim is removed, visibly** | G7, G9, G10 | The graph, its checker's output, the commit removing the orphan | Claude Code; reviewed by me |
| **G12** | Audit: **my predictions first (committed)**, then **one fresh Claude session** reviews the packet. I judge each finding as genuine or a false positive, then write the Gap Account | G11 | `audit-note.md`, the saved response (date, model, cost) | Me (predictions, verdicts, Gap Account); Claude (the review) |
| **G13** | My decision (ship, narrow, defer or stop) and the transfer reflection; the sign-off, signed or withheld; README, SOURCES and FRICTIONAL; the final audit; then I commit, push, build the zip and post to Canvas | G12 | `transfer-reflection.md`, `SIGNOFF.md`, the zip | **Me** |

## Dependencies, and whether the order is executable

- **The graph is acyclic:** G0 → G1 → {G2, G3, G4}. G4 → G5 → G6. {G2, G6} → G7. G6 → G8 → G9 → G10 (which also needs G3). {G7, G9, G10} → G11 → G12 → G13.
- **Is it executable?** It is not purely mechanical. **G2, G3, G8, G10's recovery, G12 and G13 are mine**, and nothing proceeds past them without my record. The order is executable only while I am available within the proposal's 24-hour window. G8 and G9 must happen within 24 hours of G5's observation (P4).

## Stop conditions

A failed check never leads to an identical retry.

| Condition | What happens |
|---|---|
| `config/PAUSED` exists, or the pause state cannot be read (**fail-closed**) | Supervised runs, approval processing and shortlist changes refuse to run and report `paused`. Work resumes only after my authorization is recorded in `config/pause-log.jsonl` ([REGISTER.md](../REGISTER.md), Owners) |
| Preflight fails (G4) | Stop before any request. Nothing is fetched |
| A request is not on the allow-list | Refused, and the run stops with `error`, as in JS4 |
| The listing fails, 429s or redirects | JS4's rules: at most one retry after 5 s on a timeout, never after a 429; a redirect stops the run |
| **S12 fails on the live run (G5)** | **No proposal is made.** The mismatch is reported, and I decide whether to fix and make a new run |
| More than 10 items | Batch 1 is the first 10; the rest are deferred, never dropped (APPROVAL §5) |
| An approval fails P1–P6 | Refused, with its reason. A new approval needs a new review |
| P7 is inconclusive | Deferred as `liveness unknown`, never reported as removed |
| The proposal expires | No more approvals for it. A new run is needed |
| An evaluation label and the agent disagree | Reported as it is. **Rules are not tuned on the evaluation set to raise the skip rate** |

## Budgets, and who can change them

| Budget | Limit | Source |
|---|---|---|
| Requests, live run (G5) | at most 14 (2 listing requests per board, 10 lookups) | JS4 PLAN §6, unchanged |
| Requests, P7 liveness at apply (G9) | at most 14, by the same rule | APPROVAL §3, P7 |
| Live runs for JS5 | **1** fresh supervised run, plus **at most 1 more**, only if an actual failure requires correction and re-verification. Each run has its own run ID and its own evidence. **No extra run happens automatically**; each needs my approval (gate L1) | My decision of 2026-12-12 |
| Items per review | 10 | APPROVAL §5 |
| Approval and proposal lifetime | 24 h | APPROVAL §1, P4 |
| Time per worker | 180 s | JS4 PLAN §6, unchanged |
| Claude review sessions | 1 (with its cost recorded) | My decision of 2026-12-10 |

**Only I change a budget**, by a dated entry in APPROVAL.md §8 or in this file.

## Replanning triggers

Each trigger is recorded, never hidden, as JS4's entry A was:
- S12 fails, or a JS4 check fails on new data.
- The evaluation finds a rule error (as JS4's absence audit did).
- A board is unavailable for the whole 24-hour window.
- The packet's contradiction pass (Chapter 15) finds two documents disagreeing.
