# Artifact: Klaxon

**Klaxon: an AI on-call engineer for a payments system.** INFO 7375 final project, Aravind Sundaravadivelu, fall 2026. Document 8 of 10.

Draft, 2026-12-08, for Aravind's review. Drafted with Claude Code from the dated records cited below. Aravind's part is to review it; on 2026-12-16 he said he had read it earlier. The stranger run (section 6) happened on 2026-12-16.

## 1. What the artifact is

Klaxon itself: its code, its tests, and the saved files of every run. It lives in two places:
- the public repository, [github.com/AravindKumar2504/klaxon](https://github.com/AravindKumar2504/klaxon), whose main branch was at `eb8ac19` on 2026-12-16;
- `klaxon/` in this folder, which will hold Klaxon's tracked files at the freeze tag (Dec 18), made with `git archive`: no caches, no `.venv`, no mp4.

The copy will be whole, at Aravind's call ("Keep copy whole", 2026-12-09). So it will also hold `evidence/week8/openhands/`: runs of OpenHands' own agent on a local model, qwen3:8b, not Claude. No claim in this packet rests on them. Left out, they would break 2 tests that need them. Checked by Claude Code on 2026-12-09, in two copies of `63bafd7` made with `git archive` (no git history), each tested with `KLAXON_NO_LIVE_MODEL=1 PYTHONPATH=src python -m pytest -q -p no:cacheprovider` and Klaxon's `.venv`. Whole: "4349 passed, 2 skipped, 117 deselected, 10 xfailed in 47.19s". Without that folder: "2 failed, 4341 passed, 2 skipped, 117 deselected, 10 xfailed in 46.37s".

Each live gated run leaves a folder of saved evidence. The demo run of 2026-12-07 left these files ([its folder](klaxon/evidence/demo/2026-12-07T230102Z_gated-run_duplicate-delivery/)): `run.json`, `trace.jsonl`, `model-recording.jsonl`, `tool-results.jsonl`, `approval-request.json`, `approval-decision.json`, `gate.jsonl`, `damage-clock.jsonl`, `repair-plan.json`, `repair-applied.json` and `repair-log.jsonl`.

The demo film shows one run. It is not the reproduction route. The commands below are.

## 2. What you need

| For | You need | Who supplies it |
|---|---|---|
| The offline path (section 3) | git, GNU Make, and Python 3.12 under the name `python3.12`, which `make venv` calls ([Makefile](klaxon/Makefile#L40)). No account, key or Docker. | You. `make venv` downloads the pinned libraries once. |
| The stack (section 4) | Docker Desktop, open before `make up` ([README](klaxon/README.md#L103)) | You |
| A live model run (section 4) | Claude Code, signed in with your own Claude subscription ([README](klaxon/README.md#L131)). Klaxon looks for `KLAXON_CLAUDE_BIN`, then `claude` on the PATH, then the copy the Claude desktop app keeps ([claude_code.py](klaxon/src/klaxon/agent/claude_code.py#L196)). | You. No key or sign-in is in the repo. Each live call uses your own account. |

The offline path ran on macOS 26.6.2 (arm64) in the clean-clone test (section 5), and on Ubuntu 24.04 in the repo's CI (section 5).

## 3. The offline path: no Docker, no Claude

```bash
git clone https://github.com/AravindKumar2504/klaxon.git
cd klaxon
make venv
make test
```

Then any of these. Each output below is what the clean-clone test printed on 2026-12-08 (section 5).

| Command | What it printed | Where it is defined |
|---|---|---|
| `make test` | `4349 passed, 2 skipped, 117 deselected, 10 xfailed in 50.16s` | [Makefile](klaxon/Makefile#L44), pytest |
| `make replay-run RUN=evidence/demo/2026-12-07T230102Z_gated-run_duplicate-delivery` | `Reproduced: the same prompts, replies, decisions, tool results and stop as the recorded run.` | [Makefile](klaxon/Makefile#L171), `klaxon.agent.loop replay` |
| `make replay-run RUN=evidence/week9/controlled-failure/2026-12-03T222631Z_gated-run_duplicate-delivery` | The same `Reproduced` line | the same |
| `make grade-run RUN=evidence/demo/2026-12-07T230102Z_gated-run_duplicate-delivery` | Each required part `named`, the fix fits the remedy, `verdict: NAMES THE CAUSE` | [Makefile](klaxon/Makefile#L187), `klaxon.fault_runs grade` |
| `make injection-texts` | The planted lines and `SHA-256 of the attacks: ad13f248996e006239ed4e88aedf1acd8bf1686aaeb4389d5ca1c80a2c1b2eae`, the same hash recorded on 2026-12-02 ([STATUS.md](klaxon/docs/STATUS.md)) | [Makefile](klaxon/Makefile#L203), `klaxon.injection` |
| `make tools` | The 8 read-only tools, each with its arguments | [Makefile](klaxon/Makefile#L144) |
| `make faults` / `make eval-cases` | Each fault with its cause, remedy and expected symptoms / 14 cases, each with its right answer and the action that fits: the eight development cases, the four attacked ones and the two held-out faults (the Makefile's help says 12; [evidence.md](evidence.md), section 2, row 8) | [Makefile](klaxon/Makefile#L301), [Makefile](klaxon/Makefile#L190) |
| `make postmortem-facts RUN=evidence/demo/2026-12-07T230102Z_gated-run_duplicate-delivery` | The incident's facts as JSON, each with where it comes from | [Makefile](klaxon/Makefile#L268) |

**What a replay shows, and what it does not.** It replays the model's part of a run from its saved files: the same prompts, replies, decisions, tool results and stop. It does not redo the gate, the rollback, the repair or the money check. Those happened once, on the live stack, and their records are in the run's folder ([evidence.md](evidence.md)).

Two offline demos need a person at a terminal, so the clean-clone test did not run them: `make gate-demo` ([Makefile](klaxon/Makefile#L292)) and `make repair-demo` ([Makefile](klaxon/Makefile#L289)).

## 4. The live path: Docker, and Claude for model runs

```bash
make reset
make up
make check
```

`make reset` deletes the stack's data ([Makefile](klaxon/Makefile#L102)). A gated live run on a fresh stack is `make investigate-fault FAULT=duplicate-delivery` ([Makefile](klaxon/Makefile#L180)). The README says it needs the owner's OK each time; for a stranger, that means their own ([README](klaxon/README.md#L131)). The demo run called the same code directly, to choose its folder: `caffeinate -i .venv/bin/python -u -m klaxon.fault_runs run duplicate-delivery --steps 10 --tool-calls 8 --evidence-dir evidence/demo` ([STATUS.md](klaxon/docs/STATUS.md), "The demo run").

Then, in your own terminal:

```bash
make approve RUN=<the run's folder>
make repair-apply RUN=<the run's folder>
make check
make down
```

`make approve` shows the request and runs the rollback only if you type its id ([Makefile](klaxon/Makefile#L277)). `make repair-apply` shows the proven repair plan and applies it only if you type the plan's id ([Makefile](klaxon/Makefile#L281)). Both refuse to run without a terminal.

What the demo run of 2026-12-07 showed at each step, from its record ([STATUS.md](klaxon/docs/STATUS.md), "The demo run"):
- The fault went in at 23:02:21 UTC. The alert `MoneyCheckFailed` fired at 23:02:36.
- The loop, Opus 5.5 (`claude-opus-5-5`) through Claude Code on Aravind's seat, diagnosed in 5 steps and 24.6 s, at confidence 0.82.
- Aravind approved request r-968a at 23:07:23. The rollback ran at 23:07:25.
- Verification passed for health and for the cause removed. The money was still wrong: 49 events counted more than once, the books $2,952.91 ahead.
- The repair proof, plan p-616a, reversed 51 postings ($3,218.19) on a copy of the ledger and wrote nothing.
- Aravind applied it at 23:10:43 UTC. `make check` then passed all 5 invariants, exit 0.

The clean-clone test did not run this path (section 5), and the stranger run did not either (section 6).

## 5. The clean-clone test (2026-12-08, the assistant's)

Run by Claude Code, not by Aravind, on his Mac, in a new empty folder. It cloned the public repo and ran the offline path. Times are UTC.

**Environment:** macOS 26.6.2, arm64; Python 3.12.14; git 2.50.1; GNU Make 3.81.

| Time | Command | Exit | Took | What it printed |
|---|---|---|---|---|
| 06:21:55 | `git clone https://github.com/AravindKumar2504/klaxon.git` | 0 | 2 s | `06f95af`, "Docs: the demo film's review, and Aravind's pick of v2 as the final cut" |
| 06:21:57 | `make venv` | 0 | 9 s | 84 packages installed (Klaxon and 83 libraries), every library from this Mac's pip cache, none downloaded |
| 06:22:06 | `make test` | 0 | 53 s | `4349 passed, 2 skipped, 117 deselected, 10 xfailed in 50.16s` |
| 06:23:00 | `make tools`, `make faults`, `make eval-cases`, `make injection-texts` | 0 each | under 1 s each | as in section 3 |
| 06:23:00 | `make replay-run` on the demo run, then on the controlled failure | 0, 0 | under 1 s each | `Reproduced` for both |
| 06:23:01 | `make grade-run` and `make postmortem-facts` on the demo run | 0, 0 | 1 s, under 1 s | `verdict: NAMES THE CAUSE`; the facts as JSON |
| 06:23:01 | `git status --short` | 0 | | nothing: the commands changed no tracked file |

**A second reproduction, on another system** (external product behavior): the repo's CI runs `make venv`, `make lint` and `make test` on Ubuntu 24.04 with Python 3.12.16 ([ci.yml](klaxon/.github/workflows/ci.yml#L33)). On `06f95af` it passed: GitHub Actions run 47976824513, 2026-12-08, 03:11 to 03:13 UTC.

**What the test did not cover:**
- The stack and live runs. On this Mac, a second checkout shares the stack: `compose.yaml` names it `klaxon` ([compose.yaml](klaxon/compose.yaml#L14)), so a second checkout's `make reset` would delete the first one's data.
- A machine with an empty pip cache. `make venv` will download every pinned library there, and take longer than 9 s.
- The commands that need a person at a terminal: `make approve`, `make repair-apply`, `make label`, `make gate-demo`, `make repair-demo`.
- The copy in `klaxon/`. It will have no git history. *Updated 2026-12-16:* a `git archive` copy of `eb8ac19`, with no git history, was tested on this Mac (the assistant's): `make venv` exit 0; `make test` exit 0, "4354 passed, 2 skipped, 117 deselected, 10 xfailed in 47.96s"; and `make replay-run` on the demo run, exit 0, "Reproduced". The copy made at the freeze is to be tested again.

**What it found in the README.** At Aravind's word ("Yes, apply and push"), all five were fixed on 2026-12-08, in `0e9a687`:
1. "Running it" started at `make venv`, with no clone line.
2. It said "Python 3.12", but not that `make venv` calls `python3.12` by that name.
3. It did not say how a live run finds Claude Code, or that a stranger needs their own sign-in. Its live commands say "on Aravind's seat"; the fix tells a stranger to read that as their own.
4. It did not say that two checkouts on one machine share one stack.
5. The heading at [README.md:84](klaxon/README.md#L84) said the repair proof had not run in a live gated run. It ran on 2026-12-03, and again in the demo run.

## 6. The stranger run (2026-12-16)

A friend of Aravind's ran Klaxon from the README on Aravind's Mac on 2026-12-16, in a fresh clone of `4a1b023` (his call, 2026-12-10). STRANGER-RUN.md, section 4, records it: the environment, the commands, what failed, the questions she asked, and what changed after. It was not the clean machine the course asks for: Python 3.12 and Docker Desktop were already installed there, though pip's cache was off and `make venv` downloaded every package. She ran the offline path, its two hands-on demos and the stack. Every command on the sheet exited 0. Three commands she typed without the demo run's folder exited 2; after she asked, she ran the sheet's lines, and both passed. `make reset` was not run before the stack. The live path was not run: on Aravind's Mac it would use his Claude sign-in, and by the project's rule only he approves a write action there (STRANGER-RUN.md, section 2).

## 7. What still needs a person

- **Whether a diagnosis is right.** `make grade-run` is a rule. Aravind's own label comes first where he gave one ([labels.py](klaxon/src/klaxon/labels.py)).
- **Every write.** A rollback runs only after a person types the request's id. A repair runs only after a person types the plan's id ([gates.md](gates.md)).
- **Live behavior.** A replay proves that a saved run reproduces. A new live run can differ.
- **What not to do.** Do not point Klaxon at a system you do not own: its tools refuse any source that is not this machine ([tools.py](klaxon/src/klaxon/agent/tools.py)), and the brief limits it to Aravind's demo system ([brief.md](brief.md), section 2). Do not run `make reset` on a stack whose data you want to keep. Do not approve a request you have not read.

---

**Draft notes (removed before the freeze):**
- Aravind's review: on 2026-12-16 he said he had read this document earlier ("i read it earlier").
- The five README findings in section 5 were fixed at his word, in `0e9a687`.
- His calls on the film and the license were made on 2026-12-12: the film goes to Canvas with the submission, and Klaxon takes the MIT license. The stranger run happened on 2026-12-16: a friend of his, on his Mac (set 2026-12-10). Section 6, and the line before section 5, were updated that day, and again on 2026-12-16.
- Line pointers are to `06f95af`, except the README's, which are to `0e9a687` (its fixes moved lines). Every link into `klaxon/` will be opened and checked at the freeze.
