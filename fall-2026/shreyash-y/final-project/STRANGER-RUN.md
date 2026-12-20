# Stranger run

> **Status: pending.** Someone who did not help build the project will run it from the README on their own machine. Shreyash will record what happened here. Until then this file holds only the protocol.

## The protocol

The participant gets only the [README](README.md), with no help from Shreyash unless they ask. Every question they ask counts as a finding. They follow the steps in Chapter 15's order:

1. Clone the repository and check Python, as in "Get it".
2. Run the offline path. Compare each result with the expected output in the README.
3. Trigger the controlled failure on today's code, then on v0.
4. Find the evidence for one claim of their choice in [packet/evidence.md](packet/evidence.md), and open the file it points to.
5. Optional: try the human gate in two terminals with the scripted examples.
6. Live runs only if they have Claude Code and agree to use it.

## Before the stranger: Claude Code's clean-clone rehearsal (not a stranger)

**This is not the stranger run.** Claude Code wrote the README, so it knows what each step means. A stranger does not. The rehearsal was done to find broken steps before asking someone to spend their time.

| | |
|---|---|
| Who | Claude Code, on 2026-12-16, about 03:57–04:02 EST |
| Machine | This Mac, macOS 27.2.1. Not a different machine. |
| How | <ul><li>A fresh clone of the local repository into a temporary folder. Nothing is on GitHub yet, so "Get it" was followed with a local path in place of the URL.</li><li>`git checkout shreyash-y/final-project`.</li><li>Commands run with the environment cleared: only the system `PATH` (`/usr/bin:/bin:/usr/sbin:/sbin`) and an empty `HOME`.</li><li>The README's steps followed in order, with output folders in the temporary folder in place of `/tmp`.</li></ul> |
| What worked as written | <ul><li>`python3 --version` printed 3.9.6, macOS's own Python. As the README says, the tests then stopped with the version message.</li><li>With `python3.12` by its full path: 107 tests OK; the scripted development set matched the README's expected lines exactly; the replay gave 9 rows as expected.</li><li>Today's controlled failure printed exactly what the README expects.</li><li>`mcpfw audit verify` printed OK for both logs.</li><li>`evals.setup` listed the five tools, none approved.</li><li>`agent.run` refused to start while the tools waited for review.</li><li>`mcpfw review` refused to run without a terminal.</li></ul> |
| Where it got stuck | <ul><li>**The v0 step crashed on Python 3.12** with `TypeError: 'Event' object is not callable`. The race still happened (2 lines in the outbox log), but the check never printed. v0's own scripted approver still had a thread bug that FP-CP13 fixed later. It shows only on 3.11 and 3.12, and the saved v0 runs had used 3.14.</li><li>**The README and the program disagreed about terminals.** The README said to review in terminal 1 and start the agent in terminal 2; `evals.setup` printed the opposite.</li></ul> |
| What changed (FP-CP17) | <ul><li>`tools/make_v0.py` copies v0 out of its commit, applies only that harness fix, and checks that the firewall's files match the commit. Through it, v0 failed as it should on 3.11, 3.12, 3.13 and 3.14 ([evidence/fixture-output/05-v0-through-make-v0.txt](evidence/fixture-output/05-v0-through-make-v0.txt)).</li><li>The README's v0 step uses the script.</li><li>`evals.setup` and `agent.run` now give the same terminal order as the README.</li></ul> |
| Found later, on 2026-12-19 | A second rehearsal clone filled this Mac's disk. A full clone of the course repository downloads about 1.4 GB, mostly other students' videos, to run a 1.4 MB folder. Claude Code deleted its two rehearsal clones. The README's "Get it" now fetches only this folder, with the history: a blobless sparse clone, about 15 MB. In that clone, simulated locally, the v0 step fetched v0's files on demand and reproduced the failure (FP-CP18). |
| What it could not cover | <ul><li>The interactive review: it needs a person at a terminal, and Claude Code does not answer there.</li><li>A different machine, operating system or account.</li><li>Cloning from GitHub.</li><li>Live runs.</li><li>Whether the README's words make sense to someone who did not write them. Only the stranger can show that.</li></ul> |

## The record

| | |
|---|---|
| Who | **pending.** Named only if they agree; otherwise described by role, such as "a classmate in another section". |
| When | **pending** |
| Machine, OS, Python | **pending** |
| What they did | **pending** |
| Where they got stuck, and what they asked | **pending** |
| What Shreyash changed in response, with the commit | **pending** |
| A second run after the changes, and what still did not work | **pending** |
