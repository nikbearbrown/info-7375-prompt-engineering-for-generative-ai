# Stranger run: Klaxon

**Klaxon: an AI on-call engineer for a payments system.** INFO 7375 final project, Aravind Sundaravadivelu, fall 2026.

Draft, 2026-12-10, for Aravind's review. Drafted with Claude Code from the dated records cited below. The run happened on 2026-12-16, on Aravind's Mac. Section 4 records it (filled in 2026-12-16).

## 1. What the course asks

Someone who did not help build Klaxon runs it from its README "on a clean machine". This file records "who it was, what they did, where they got stuck, and what you changed". If nobody can, Aravind will run a clean clone himself, and this file will say so (section 5).

This run was not on a clean machine. At Aravind's call (2026-12-10), a friend of his ran it on his Mac, in a fresh clone, on 2026-12-16. Section 2 says what that left untested.

## 2. Before the stranger run

A clean-clone test ran on 2026-12-08 ([artifact.md](artifact.md), section 5). It was the assistant's, not Aravind's. It cloned the public repo into an empty folder and ran the offline path. Every command passed. It found five gaps in the README. At Aravind's word, all five were fixed in `0e9a687`.

It did not cover four things. The friend's run will cover two:
- the stack, in Docker (part B);
- the commands that need a person at a terminal: `make repair-demo`, `make gate-demo` and `make approve` (part A).

It will leave two:
- **A machine that is not Aravind's.** Python 3.12 and Docker Desktop are already installed on his Mac, and the stack has run there before. So the setup a new machine needs will not be tested. Pip's cache will be off for the run, so `make venv` will download every package.
- **A live gated run.** On his Mac it would run on his Claude sign-in, and only Aravind approves a write action on his demo system ([DECISIONS.md](klaxon/docs/DECISIONS.md#L619)). The friend could not run it alone, so it is left out. The live path is on record from the demo run of 2026-12-07 ([evidence.md](evidence.md), section 5).

## 3. The sheet

**Before the friend starts (Aravind).**
1. Check that no run of his own is going.
2. Open Docker Desktop, run `make reset` in his own checkout, then quit Docker Desktop. Every checkout on his Mac drives the same stack ([README.md](klaxon/README.md#L129)), so the friend's `make up` will start a fresh one. `make reset` deletes the stack's data and nothing else.
3. Hand the friend the part below. Then stay out of the way.

**For the friend.**

> **Thank you for trying Klaxon.** You did not help build it. That is the point. Please follow its README as written, and note every place it lets you down.
>
> **Before you start**
> - You are on Aravind's Mac. Git, GNU Make, Python 3.12 and Docker Desktop are already installed ([README.md](klaxon/README.md#L103)).
> - Type every command yourself, in Terminal. If you look anything up, note where.
> - In every Terminal window you open for this run, type these two lines first:
>   - `export PIP_NO_CACHE_DIR=1`. Pip then downloads every package, as on a new machine.
>   - `export KLAXON_NO_LIVE_MODEL=1`. Klaxon then refuses every call to Claude, so nothing runs on Aravind's sign-in ([README.md](klaxon/README.md#L131)).
> - Make a new, empty folder, such as `~/klaxon-stranger`, and clone into it.
> - If you get stuck, try for 10 minutes before you ask Aravind. Write down each question you ask him, word for word, and his answer.
> - When you copy output, put `~` in place of the home folder's path.
> - Note the time you start each command, its exit code, how long it took, and its last line.
>
> **Part A: offline, no Docker, no Claude**
> 1. Follow "Running it" ([README.md](klaxon/README.md#L101)) from the clone line through `make test`. On 2026-12-08, on this Mac, `make test` took 53 s.
> 2. Then run these, from the README's table:
>    - `make replay-run RUN=evidence/demo/2026-12-07T230102Z_gated-run_duplicate-delivery`
>    - `make grade-run RUN=evidence/demo/2026-12-07T230102Z_gated-run_duplicate-delivery`
>    - `make tools`
>    - `make repair-demo`. It asks you to type the repair plan's id.
>    - `make gate-demo`. It prints a folder and waits. In a second terminal, run `make approve RUN=<that folder>`, read the request, and type its id to approve, or anything else to deny.
>
> **Part B: the stack, in Docker, no Claude**
> 1. Open Docker Desktop first.
> 2. `make up`, then `make check`, then `make down`.
>
> **When you are done,** give Aravind your notes: the commit you cloned (`git rev-parse --short HEAD`), each command with its time, exit code, duration and last line, where you got stuck, the questions you asked, and anything you looked up.

**After (Aravind).** Check that the friend's `make down` ran, then quit Docker Desktop. The friend's folder can then be deleted: the notes hold the record.

## 4. The record

Taken during the run from her two Terminal tabs: each command's start time, to the second, from the process list; its exit code, from the `echo $?` she typed after it; and its last line. The home folder is written `~`, and the temp folder `$TMPDIR`.

Every command on the sheet exited 0. Three that she typed with no `RUN=`, or the wrong one, exited 2 (below).

| | |
|---|---|
| Who | A friend of Aravind's. She asked not to be named here. |
| Helped build Klaxon? | No. |
| When (UTC) | 2026-12-16, 16:42 to 17:22 (11:42 AM to 12:22 PM in Boston). |
| Machine | Aravind's MacBook Air: macOS 26.6.2 (25G83), Apple silicon (`arm64`), `Python 3.12.14`, `Docker version 29.8.2`. |
| How clean | Not a clean machine (section 2). A new, empty folder, `~/klaxon-stranger`. In both tabs, both lines first: `PIP_NO_CACHE_DIR=1`, so `make venv` downloaded all 83 packages it installed; and `KLAXON_NO_LIVE_MODEL=1`. Docker Desktop was off before the run and off again after it. `make reset` (section 3) was not run before part B: her `make up` started the stack on its four existing volumes (it created none), and `make check` found no events, payments or refunds in them. |
| Aravind's part | Not in the room. His words: "i wasnt there". |
| Commit cloned | `4a1b023` |
| Parts run | A, B |

**Commands.** Tab 1 unless marked "tab 2".

| Time (UTC) | Command | Exit | Took | Last line |
|---|---|---|---|---|
| 16:42 | `export PIP_NO_CACHE_DIR=1`, then `export KLAXON_NO_LIVE_MODEL=1` | | | |
| 16:42 | `mkdir ~/klaxon-stranger`, then `cd ~/klaxon-stranger` | | | |
| 16:47:07 | `git clone https://github.com/AravindKumar2504/klaxon.git` | 0 | about 1 s | `Resolving deltas: 100% (4380/4380), done.` |
| 16:47 to 16:51 | `cd klaxon` | 0 | | |
| 16:51:37 | `make venv` | 0 | 14 s | `[notice] To update, run: ~/klaxon-stranger/klaxon/.venv/bin/python3.12 -m pip install --upgrade pip` |
| 16:55:58 | `make test` | 0 | 56 s | `4354 passed, 2 skipped, 117 deselected, 10 xfailed in 50.28s` |
| 16:57 to 17:03 | `make replay-run` | 2 | under 1 s | `make: *** [replay-run] Error 2` |
| 16:57 to 17:03 | `make replay-run RUN=evidence/demo` | 2 | under 1 s | `make: *** [replay-run] Error 2` |
| 16:57 to 17:03 | `make grade-run RUN=evidence/demo` | 2 | under 1 s | `make: *** [grade-run] Error 2` |
| 17:03:37 | `make tools` | 0 | under 1 s | the eighth tool, `money_check`, and its arguments |
| 17:04:10 | `make repair-demo`; she typed `p-f588` to apply the plan, then again to undo it | 0 | 39 s | `Every step is in $TMPDIR/klaxon-repair-demo-2tmhm096/repair-log.jsonl.` |
| 17:05:38 | `make gate-demo` | 0 | 5 min 39 s | out of the tab's reach by then; its log, `gate.jsonl`, ends `done`: the made-up ledger consumer redeployed with `LEDGER_HANDLER=idempotent` |
| 17:06 to 17:09, tab 2 | the two `export` lines | | | |
| 17:06 to 17:09, tab 2 | `make approve RUN=$TMPDIR/klaxon-gate-demo-0myvc6rg`, in the wrong folder | | | `make: *** No rule to make target 'approve'.  Stop.` |
| 17:06 to 17:09, tab 2 | `cd ~/klaxon-stranger/klaxon` | | | |
| 17:10:22, tab 2 | `make approve RUN=$TMPDIR/klaxon-gate-demo-0myvc6rg`; she read request `r-796a` and typed its id | 0 | 54 s | `Approved. The run acts now, if the stack still is as it was planned on.` |
| before 17:14 | Docker Desktop, opened | | | |
| 17:14:07 | `make up` | 0 | 16 s | `✔ Container klaxon-ledger-consumer-1 Healthy 13.5s` |
| 17:14:52 | `make check` | 0 | 2 s | `RESULT: money check PASSED` |
| 17:15:21 | `make down` | 0 | 5 s | `✔ Network klaxon_default Removed 0.1s` |
| 17:22:20 | `make replay-run RUN=evidence/demo/2026-12-07T230102Z_gated-run_duplicate-delivery` | 0 | under 1 s | `Reproduced: the same prompts, replies, decisions, tool results and stop as the recorded run.` |
| 17:22:43 | `make grade-run RUN=evidence/demo/2026-12-07T230102Z_gated-run_duplicate-delivery` | 0 | under 1 s | `verdict: NAMES THE CAUSE` |

The gate demo's exit code is from her notes: its `echo $?` line had scrolled out of the tab's reach. The three failed commands each took under half a second, too short for the process list to time; they ran between `make test` and `make tools`.

**Where she got stuck.**
1. Part A, the demo run's replay and grade. She typed `make replay-run` with no `RUN=`, then `RUN=evidence/demo` for it and for `make grade-run`. Each exited 2: `Cannot replay .: FileNotFoundError: [Errno 2] No such file or directory: 'trace.jsonl'`, then the same for `evidence/demo/trace.jsonl` and `evidence/demo/run.json`. `evidence/demo` holds two runs' folders, and the sheet's two lines name one of them; the README's table wrote only `RUN=...` (fixed after the run, below). She went on with part A. After part B she asked, word for word: "what baout the 3 errors in between during replay? were they expected? or do iahve t oredo". The answer (the assistant's): no; `RUN=` named the folder above the run's own folder, and the run's files were in her clone; then the sheet's two lines, given again. She ran them at 17:22: "Reproduced", and "NAMES THE CAUSE".
2. Part A, the approval. The second tab she opened started in the folder the chat app works in, not in her clone, and `make approve` there ran nothing (`No rule to make target 'approve'`). She went to her clone without help and approved `r-796a` at 17:11:16, four and a half minutes before it would have expired. Afterwards she asked, word for word: "wy are w ein job search agent". The answer: that folder is the chat app's own, and had no part in the run.

**Help she had.** A chat on Aravind's Mac (the assistant's) gave her the sheet's steps one at a time: the two `export` lines, the folder lines (`mkdir ~/klaxon-stranger`, `cd ~/klaxon-stranger`), the repository's address, and to follow the README's "Running it" from the clone line through `make test`. It gave her no command from "Running it". At her word ("can u note down the tiings of every thign for me"), it kept the times. Its two answers are above. She asked Aravind nothing and looked nothing up. Her words: "didnt ask anything, run by mesklf reading readme".

**What changed after.** Two README fixes for what she hit, each appended inside its line, so no line moved: the `make replay-run` and `make grade-run` rows now say which folder `RUN=` names, with the demo run's folder as the example, and the `make gate-demo` row says the second terminal is in the same folder. Klaxon `eb8ac19`, pushed to main on 2026-12-16 at Aravind's word: "commit and push".

**What she did not run, and why.** The live gated run (section 2).

## 5. If nobody can run it

Aravind will run a clean clone himself, from the README, typing each command. The first line of this file will then say that it was him, not a stranger. Two limits will apply:
- His pip cache is warm, so `make venv` will not show a first download ([artifact.md](artifact.md), section 5).
- On his Mac, every checkout drives the same stack ([README.md](klaxon/README.md#L129)). A `make reset` in the new clone deletes the stack's data for his main checkout too.

The clean-clone test of 2026-12-08 does not count as his run. It was the assistant's.

---

**Draft notes (removed before the freeze):**
- His calls, 2026-12-10: a friend of his runs it ("A friend of mine run it here only"), all on his Mac ("No, all here"). Handing section 3 over is his to do.
- Defaults for him to keep or change: the 10-minute wait before asking for help; pip's cache off and `KLAXON_NO_LIVE_MODEL=1` for the run; `make reset` before the friend starts; the live part left out; the friend not named without their OK.
- Checked on 2026-12-10, the assistant's, in Klaxon's worktree at `cd6bbe2`, not a fresh clone. With `KLAXON_NO_LIVE_MODEL=1`: `make test` passed (exit 0, 47 s), `make replay-run` on the demo run printed "Reproduced", `make grade-run` gave "verdict: NAMES THE CAUSE", and `make tools` ran (exit 0). With `PIP_NO_CACHE_DIR=1`, `pip cache dir` says the cache is disabled. Not checked: `make venv` with the cache off.
- His calls' lines in Klaxon's DECISIONS.md were committed at his word on 2026-12-12, not pushed. Link them once they are pushed.
- Every `README.md` line pointer here, and DECISIONS.md line 619, was checked at `cd6bbe2` on 2026-12-10. `make test`'s 53 s is from [artifact.md](artifact.md), section 5.
- Section 4 was filled in on 2026-12-16 from her two tabs (the process list for the times, her `echo $?` lines for the exit codes), the run's logs, her answers in the chat and checks run after it. Her own notes, as she pasted them, are kept outside the repo.
