# Stranger run: Klaxon

**Klaxon: an AI on-call engineer for a payments system.** INFO 7375 final project, Aravind Sundaravadivelu, fall 2026.

Draft, 2026-12-10, for Aravind's review. Drafted with Claude Code from the dated records cited below. The run has not happened yet. A friend of Aravind's will do it on Aravind's Mac, Dec 14 to 15. Section 4 stays empty until then.

## 1. What the course asks

Someone who did not help build Klaxon runs it from its README "on a clean machine". This file records "who it was, what they did, where they got stuck, and what you changed". If nobody can, Aravind will run a clean clone himself, and this file will say so (section 5).

This run will not be on a clean machine. At Aravind's call (2026-12-10), a friend of his will run it on his Mac, in a fresh clone. Section 2 says what that leaves untested.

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

To fill in after the run. Past tense only for what happened.

| | |
|---|---|
| Who | A friend of Aravind's. Named only with their OK. |
| Helped build Klaxon? | No. |
| When (UTC) | |
| Machine | Aravind's Mac: system and version, chip, `python3.12 --version`, Docker's version. |
| How clean | Not a clean machine (section 2). A new folder? Pip's cache off? `make reset` before part B? |
| Aravind's part | In the room? Each question he answered, and when. |
| Commit cloned | |
| Parts run | A, B |

**Commands.**

| Time (UTC) | Command | Exit | Took | Last line |
|---|---|---|---|---|
| | | | | |

**Where they got stuck.** For each: the step, what they saw, what they tried, the question they asked (word for word), and the answer.

**What changed after.** For each: the fix, its commit, and Aravind's word on it.

**What they did not run, and why.** The live gated run (section 2).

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
