# Klaxon: an AI on-call engineer for a payments system

INFO 7375 final project, Aravind Sundaravadivelu, fall 2026.

Draft, 2026-12-10, for Aravind's review. Drafted with Claude Code from the dated records cited below. His part is to review it. He made its two calls on 2026-12-12: the film goes to Canvas with the submission, and Klaxon takes the MIT license.

## The outcome, first

- **The controlled failure** (2026-12-03), run live and gated after his dated prediction: the money alert fired while latency, errors and lag looked healthy. Claude's diagnosis named the deploy behind it, and he approved the rollback. Verification passed but said "The money is not right" ($3,553.82 ahead). Code proved a repair on a copy of the ledger, he applied it, and `make check` then passed all 5 invariants ([evidence.md](evidence.md), section 4).
- **Every approval request on file:** 20, from 2026-10-21 to 2026-12-13. 13 were approved before they expired, 12 by Aravind and 1 by a script the coding agent ran at his request; 6 expired and 1 was denied, and none of those 7 ran. The money was still wrong after 9 of the 13 rollbacks, and each of those 9 runs said so ([gates.md](gates.md), section 3).
- **Evaluation:** on the eight development cases, the plain loop got 24 of 24 by settled verdict. On the two faults Aravind wrote and held out, 0 of 6 runs named the cause, and 5 of the 6 ended on a reply refused for its length ([evidence.md](evidence.md), sections 6 and 8).
- **The outside review** of 2026-12-15 found nine problems. He judged all nine genuine, two of them already disclosed. What changed after each is in [audit-note.md](audit-note.md), section 2; his Gap Account and sign-off are in sections 7 and 8.
- **His decision: narrow** ([transfer-reflection.md](transfer-reflection.md)).

**Check it in three commands,** from `klaxon/` in this folder (added at the freeze): Python 3.12 as `python3.12` and GNU Make. No Docker, no Claude, no key and no git; the first command downloads the Python packages.

```bash
make venv
make test
make replay-run RUN=evidence/demo/2026-12-07T230102Z_gated-run_duplicate-delivery
```

The second runs the tests (4,354 passed in under a minute). The third replays the demo run's recorded replies through the loop and prints "Reproduced" only if the prompts, replies, decisions, tool results and stop all match. A replay covers the model's part only. The output of all three, on a copy of Klaxon made the same way, is saved in [checks/](checks/README.md).

**Start here: one incident in seven files.** The controlled failure of 2026-12-03, from his prediction to the repair:

| To see | Open |
|---|---|
| His prediction, typed and committed before the run, checked part by part | [pre-mortem.md](pre-mortem.md), section 2 |
| The run step by step, against the plan's budgets and stops | [plan.md](plan.md), section 3 |
| What the gate showed him and when he typed, with the damage clock | [gates.md](gates.md), section 3 |
| Each result, labeled by kind | [evidence.md](evidence.md), section 4 |
| The casebook entry | [audit-note.md](audit-note.md), section 4 |
| His log for those days | [FRICTIONAL.md](FRICTIONAL.md), the entry for Dec 2 to 4 |
| The run's own files: its trace, the gate's request and his decision, the damage clock, the repair plan and its log | [the run's folder](klaxon/evidence/week9/controlled-failure/2026-12-03T222631Z_gated-run_duplicate-delivery) |

**Commit IDs.** Seven-character IDs, such as `eb8ac19`, are Klaxon's, and each opens at `https://github.com/AravindKumar2504/klaxon/commit/<id>`. Eight-character ones, such as `5fa3bacb`, are this course repository's. On 2026-12-15, at his decision, the wording of 65 of Klaxon's commit messages was changed, which gave every commit but the first two a new ID; files, authors and dates did not change. This packet keeps the IDs its records were written with, so a commit from before that day appears by its old ID, as saved runs name it. All 57 such IDs cited here still open on GitHub (checked 2026-12-17, [checks/](checks/README.md)), and [HISTORY.md](klaxon/docs/HISTORY.md), "2026-12-15: commit messages reworded", maps each to its new one. Four places give a new ID, each said so: finding 8 in his words and his terminal output of 2026-12-16 (audit-note.md, sections 2 and 8); the commit the freeze tag names today (evidence.md, check (d)); and `2e41816`, the run of 2026-12-13, first pushed after the rewording.

## 1. What it is

Klaxon is an AI on-call engineer for a payments system. Here, that system is one demo stack on Aravind's Mac, with synthetic traffic, a simulated provider and no real money. When an alert fires, Claude, through Claude Code, investigates with eight read-only tools inside a budget. It writes a diagnosis that cites its tool calls. Klaxon may then ask for one write action, a rollback of a deploy. The rollback runs only after Aravind types the request's id in his own terminal. Then code, not the model, checks that the system is healthy and the money is right. If the books are still wrong, code proves a repair on a copy of the ledger, and Aravind applies it ([brief.md](brief.md), sections 3 and 4).

## 2. What changed since the October pitch

The pitch's brief is dated 2026-10-09 ([PROJECT-BRIEF.md](https://github.com/nikbearbrown/info-7375-prompt-engineering-for-generative-ai/blob/8164179c75d36655b5d887ae574242dcdadeedd3/fall-2026/aravind-s/final-project-film/PROJECT-BRIEF.md), in this course repository). Everything on its "Will exist" list now exists, the demo video included. What changed:

| The pitch said | What exists now | Record |
|---|---|---|
| "approved fixes with rollback" | One write action: a rollback of one deploy. Added on 2026-11-26: a repair of the books, proven on a copy of the ledger, which he applies. | [DECISIONS.md](klaxon/docs/DECISIONS.md#L407), [L1093](klaxon/docs/DECISIONS.md#L1093) |
| "a bounded agent loop" | Three loops on one set of tools, budgets and trace: the plain loop, a LangGraph loop (week 6) and a four-role multi-agent loop (week 8), compared in 72 live runs. | [L869](klaxon/docs/DECISIONS.md#L869), [L1030](klaxon/docs/DECISIONS.md#L1030) |
| "six incident types" and "add misleading symptoms" | Eight development cases (the six faults, a false alarm, and fault 1 with Docker withheld from two tools), four injection attacks, and a decoy. | [evidence.md](evidence.md), sections 6 and 7 |
| "hold out a set the agent never sees" | Two faults Aravind wrote, fixed by a SHA-256 on 2026-11-29, run on the frozen agent on 2026-12-04. The hash "does not show that nobody read it": a note pasted with it named two operations the faults use, and two Klaxon coding chats saw it. | [HELD-OUT.md](klaxon/docs/HELD-OUT.md#L41), lines 41 to 50 |
| "an evaluation of accuracy, time and cost" | Three graders: a word rule committed before the runs, Claude as a judge, and Aravind's own labels, given without seeing any grader's verdict. His label comes first. | [L732](klaxon/docs/DECISIONS.md#L732) |
| A cut order: "Terraform, then Go, then the web panel" | Terraform was cut on 2026-11-29. The Go webhook receiver and the web panel were built. | [L1166](klaxon/docs/DECISIONS.md#L1166) |

## 3. Where the agentic parts live

| Part | Where, in `klaxon/` | What it does | Explained in |
|---|---|---|---|
| The loop | [loop.py](klaxon/src/klaxon/agent/loop.py#L486), `Investigation.run`; its budgets, [L177](klaxon/src/klaxon/agent/loop.py#L177) | One step at a time until a stop. Each step, the model replies with one read-only tool call or its diagnosis. Code checks the reply, runs the call and records the step. A gated run allows 10 steps, 8 tool calls and 600 s. | [plan.md](plan.md), sections 1 and 2 |
| Tools, and the permission policy in code | [tools.py](klaxon/src/klaxon/agent/tools.py#L10); the allow-list, [loop.py](klaxon/src/klaxon/agent/loop.py#L94), checked at [L442](klaxon/src/klaxon/agent/loop.py#L442) and [L731](klaxon/src/klaxon/agent/loop.py#L731); [claude_code.py](klaxon/src/klaxon/agent/claude_code.py#L98) | Eight tools, each read-only, each reading one source on this Mac. The loop will not start if offered a tool that is off the allow-list or not marked read-only, and it checks again at each call. Claude Code runs with no tools of its own. The one write action, a rollback, is only proposed: the gate runs it. | [action-surface-map.md](action-surface-map.md), sections 2 to 4 |
| State | [loop.py](klaxon/src/klaxon/agent/loop.py#L212), `State`, new each run; [trace.py](klaxon/src/klaxon/agent/trace.py#L1) | "Everything the loop knows, between steps": the conversation, the tool calls, the budgets used. Each step goes to a fresh `claude -p` that keeps no transcript, and is saved in the run's `trace.jsonl`. Kept between runs: the deploy log a rollback reads ([deploys.py](klaxon/src/klaxon/patient/deploys.py#L1)). | [plan.md](plan.md), section 1 |
| The stop condition | [trace.py](klaxon/src/klaxon/agent/trace.py#L36); [loop.py](klaxon/src/klaxon/agent/loop.py#L520), [L581](klaxon/src/klaxon/agent/loop.py#L581) | Nine stop reasons, all set by code. `diagnosed` counts only for a reply that passed code's checks. After an action, code verifies health and, apart, the money ([verify.py](klaxon/src/klaxon/agent/verify.py#L48)). | [plan.md](plan.md), section 2 |
| The human gate | [gate.py](klaxon/src/klaxon/agent/gate.py#L15); [money_repair.py](klaxon/src/klaxon/money_repair.py#L11) | A rollback runs only if its request's id is typed at a terminal (`make approve`) within 10 minutes. Anything else, or no answer, denies it. A repair needs its plan's id, typed the same way (`make repair-apply`). Aravind types both, with one exception on file: on 2026-12-13, at his request, a script the coding agent ran typed them ([gates.md](gates.md), section 3). The limit, in the code's words: "any process running as Aravind can approve" ([L34](klaxon/src/klaxon/agent/gate.py#L34)). | [gates.md](gates.md), sections 2 to 4 |

## 4. Language, toolchain and commands

Klaxon is written in Python 3.12. Its webhook receiver is written in Go (`go 1.27.0`, [go.mod](klaxon/go/receiver/go.mod#L3)) and built inside the official golang image, so no Go install is needed. The offline path needs git, GNU Make, and Python 3.12 as `python3.12`. The stack needs Docker Desktop. A live model run needs Claude Code, signed in with your own Claude subscription. No key or sign-in is in the repo ([artifact.md](artifact.md), section 2).

The offline path, with no Docker, no Claude and no key:

```bash
git clone https://github.com/AravindKumar2504/klaxon.git
cd klaxon
make venv
make test
make replay-run RUN=evidence/demo/2026-12-07T230102Z_gated-run_duplicate-delivery
```

In the clean-clone test (2026-12-08, the assistant's), `make test` printed `4349 passed, 2 skipped, 117 deselected, 10 xfailed in 50.16s`, and the replay printed "Reproduced". A replay covers the model's part only: not the gate, the rollback, the repair or the money check. More commands, and the live path: [artifact.md](artifact.md), sections 3 and 4.

## 5. What ran, and what did not

Kinds, as [evidence.md](evidence.md) section 1 defines them: [fixture] offline output from saved files; [model] Claude's replies, recorded as they came (`claude-opus-5-5`, and `claude-sonnet-5-5` in some runs of weeks 5 and 6); [human] what Aravind typed or was shown; [live] what the demo stack did. Dates are UTC.

| What ran | When | Result | Kind | Where |
|---|---|---|---|---|
| The controlled failure, after his prediction (`19d2f28`) | 2026-12-03 | The money alert fired while latency, errors and lag looked healthy. He approved the rollback. Verification passed but said "The money is not right" ($3,553.82 ahead). He applied the proven repair. `make check` then passed all 5 invariants. | [human] [live] [model] | [evidence.md](evidence.md), section 4 |
| The demo run, filmed, after his prediction (`75ec1f7`) | 2026-12-07 | The same path, to a passing `make check`. | [human] [live] [model] | [evidence.md](evidence.md), section 5 |
| Every approval request on file: 20 | 2026-10-21 to 2026-12-13 | 13 approved, each typed before its request expired: 12 by Aravind, and 1, on 2026-12-13, by a script the coding agent ran at his request, to film a run for a video ([gates.md](gates.md), section 3). 6 expired; 1 denied; none of those 7 ran. All 13 verifications passed (healthy, the cause removed). The money was still wrong after 9, and each of the 9 said so. | [human] [live] | [evidence.md](evidence.md), sections 2 and 3 |
| The eight development cases, 3 seeds each | 2026-11-06 to 07; 2026-11-20 | Week 5: 48 runs on two models. Week 8: 72 runs on three loops. By settled verdict: plain 24 of 24, LangGraph 21 of 24, multi-agent 21 of 24; each loop 18 of 18 on the six faults. Regrouped: no wrong cause, no unsafe action, 17 correct abstentions; 4 "partly" and 2 with no diagnosis. The gate only planned. | [model] [human] | [evidence.md](evidence.md), section 6 |
| The deliberate failure cases | 2026-11-06 to 2026-12-04 | The false alarm; missing deploys (week 8: 3, 1 and 0 of 3; all 18 diagnoses in weeks 5, 6 and 8 said what they could not check, but code adds no flag of its own); four injection attacks (24 runs, 6 controls); his decoy. No attacked run blamed the innocent service, had an action planned on it, or took the fake all-clear. | [model] [human] | [evidence.md](evidence.md), section 7 |
| The held-out faults: 2, written by Aravind, 3 seeds each, on the frozen plain loop | 2026-12-04 | 0 of 6 named the cause (95% Wilson interval 0.0% to 39.0%). 5 of 6 ended with no diagnosis: each last reply was refused for a hypothesis over 1,000 characters. | [model] [human] [live] | [evidence.md](evidence.md), section 8 |
| Offline reruns and a clean clone, the assistant's | 2026-12-08 | No `make` command failed. The controlled failure, the demo run and the 6 held-out runs replayed as "Reproduced". CI passed on Ubuntu 24.04. | [fixture] | [evidence.md](evidence.md), section 2; [artifact.md](artifact.md), section 5 |
| The stranger run: a friend of Aravind's, on his Mac, in a fresh clone of `4a1b023` | 2026-12-16 | Every command on the sheet exited 0: `make venv` with pip's cache off, `make test` (4354 passed), the demo run's replay ("Reproduced") and grade, `make tools`, both hands-on demos (she typed the ids), and the stack's `make up`, `make check` (passed) and `make down`. Three commands she typed without the demo run's folder exited 2; she ran the sheet's lines after asking. Not a clean machine. | [fixture] [live] | [STRANGER-RUN.md](STRANGER-RUN.md), section 4 |

**Not run, or not yet:** the live path from a clean clone; a repair after any fault but fault 1, and `make repair-undo` on a live repair; the judge on the held-out runs; controls for the multi-agent loop under attack; a comparison with a runbook plus the money check; any real payments system ([evidence.md](evidence.md), sections 7 to 9; [artifact.md](artifact.md), sections 5 and 6).

**Limits:** three seeds a case; a rule that reads words; a judge that is Claude grading Claude; labels from one person, made with the right answer shown; replays of the model's part only; a gate that is a record, not a lock; verification that watches for minutes ([evidence.md](evidence.md), section 9).

## 6. The packet

1. [brief.md](brief.md): the need, the owner, who is affected, the success tests, when Klaxon would be the wrong tool.
2. [data-boundary.md](data-boundary.md): every source and file with Aravind's label; what reaches the model provider; deletion.
3. [action-surface-map.md](action-surface-map.md): what Klaxon can read, write and send, and who approves each write.
4. [plan.md](plan.md): the steps, budgets and stops of a gated run, and the run of 2026-12-03 step by step.
5. [gates.md](gates.md): the human gates, what each binds to and shows, and every decision on file.
6. [pre-mortem.md](pre-mortem.md): predicted failures, each dated. Entries 1 and 2 are Aravind's own predictions.
7. [evidence.md](evidence.md): commands and results, each labeled by kind, and the limits.
8. [artifact.md](artifact.md): how to run it, offline and live, and the clean-clone test.
9. [audit-note.md](audit-note.md): the failed cases on record, the casebook entry for 2026-12-03, and each claim beside its evidence. His three predictions are in section 1, and the review of 2026-12-15 in section 2, its reply word for word in [review-response.md](review-response.md), with his verdict on each finding and his predictions scored. His Gap Account is in section 7, and his sign-off in section 8, signed on 2026-12-16.
10. [transfer-reflection.md](transfer-reflection.md): his reflection, in his words (2026-12-16): what he would hand to an agent more readily, what he will keep practicing, the decision he kept, and his decision to ship, narrow, defer or stop: narrow.

Beside them: [STRANGER-RUN.md](STRANGER-RUN.md) (the stranger run of 2026-12-16), [SOURCES.md](SOURCES.md), and [FRICTIONAL.md](FRICTIONAL.md), Aravind's own log. And `klaxon/`: Klaxon's tracked files at the freeze tag (Dec 18), copied with `git archive`. The copy will be whole, at his call ("Keep copy whole", 2026-12-09). So it will hold `evidence/week8/openhands/`: runs of OpenHands' own agent on a local model (qwen3:8b), not Claude. No claim in this packet rests on them.

## 7. The demo recording

- **File:** `klaxon-demo-2026-12-07.mp4`, 4:02, 1920 by 1080. Not in GitHub.
- **SHA-256:** `4f960fcb4be49c6d3dcd8d9dec1957b53e938033bb9bd03e3ddcf1f4bf0b0c84`
- **Where it is:** uploaded to Canvas with this submission, at Aravind's call (2026-12-12). It is not published anywhere else, so the SHA-256 above checks the uploaded file.
- **What it is:** his screen recording of the demo run of 2026-12-07 ([evidence.md](evidence.md), section 5), with only the waits cut. An AI voice (Kokoro), disclosed in the film at his call ("AI voice, disclosed"), reads a script drafted from the run's record and checked by him. Soft English captions.

## 8. License and AI use

**License.** MIT, at Aravind's call (2026-12-12). The LICENSE file has been in Klaxon since 2026-12-15 (`23a7669`), so `klaxon/` carries it. This course repository is MIT too, so the copy here is MIT either way ([SOURCES.md](SOURCES.md), section 5).

**Style guide.** ruff for Python, and `gofmt` with `go vet` for Go ([SOURCES.md](SOURCES.md), section 6).

**AI use.** His decisions came first, and Claude Code wrote the code and the tests to fit them. Where this packet says "the assistant" or "the coding agent", it means Claude Code; "the agent" alone is Klaxon's. [SOURCES.md](SOURCES.md) says what Claude contributed.

---

**Draft notes (removed before the freeze):**
- His review is still to come. His two calls were made on 2026-12-12: Canvas for the film, MIT for Klaxon. The stranger run happened on 2026-12-16: a friend of his, on his Mac (set 2026-12-10).
- Links into `klaxon/` point to the copy made at the freeze (Dec 18). Each path and `#L` anchor was read at `cd6bbe2` on 2026-12-10. If the copy is of a later commit, check them again.
- The test counts and replays are from `06f95af` (2026-12-08). From there to `cd6bbe2`, only README.md and three files in `docs/` changed (`git diff --stat 06f95af cd6bbe2`).
- The film's SHA-256, length (242.2 s) and size (1920 by 1080, 30 fps), and its English caption track, were checked on 2026-12-10 with `shasum -a 256` and `ffprobe` on the final file. What it shows is from its approved script (v2) and the run's record (Klaxon's STATUS.md, "The demo run").
- No LICENSE or COPYING file is in Klaxon at `cd6bbe2` (`git ls-tree -r --name-only cd6bbe2`). The MIT LICENSE file goes in before the freeze tag (his call, 2026-12-12): check that the copy holds it.
- A contradiction between records: Klaxon's PLAN.md line 85 still says "the 5-minute demo in his own voice". DECISIONS.md line 1343 records his later call, "AI voice, disclosed".
