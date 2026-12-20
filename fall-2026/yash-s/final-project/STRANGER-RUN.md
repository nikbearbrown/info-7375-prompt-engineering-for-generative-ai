# The stranger run — Final project

*Instructions and template drafted by Claude Code on 2026-12-19. **Status: not run yet.** Everything under "[The record](#the-record)" is mine to fill in from the actual run; nothing there is a result until I write it. Claude Code's preflight, which is **not** a stranger run, is summarized at the end.*

The brief asks for someone who did not help build the project to run it from [README.md](README.md) on a clean machine, and for this file to say who it was, what they did, where they got stuck and what I changed. If I cannot find anyone, I say so here and describe how I tested from a clean clone myself.

## Before the run (my steps)

1. **Commit and push.** A clone downloads from GitHub. On 2026-12-19 my branch was 33 commits ahead of `origin/main`, so a clone made before my push would not contain this project as it is now.
2. **Check the push:** the folder on GitHub shows this file, and its latest commit is the one I just pushed. I write that commit in the record below.
3. **Send the tester the message below.** Then I watch, or wait for their notes, and do not help unless they are stuck. Each time I help, I note what I said: help I had to give is a README problem until shown otherwise.

## The message to send

> Could you test the README of my class project on your own computer? It takes about 15 minutes, plus an optional 25-minute step. You need Python 3.9 or later, git and a web browser; nothing is installed, no account or key is needed, and apart from downloading the repository nothing uses the internet. Please follow the README section "Running it from a fresh clone" exactly as written, from here: https://github.com/nikbearbrown/info-7375-prompt-engineering-for-generative-ai/tree/main/fall-2026/yash-s/final-project
>
> Please note: your operating system and `python3 --version`; each command you ran and whether its output matched what the README says; anything that confused you or failed; and how long it took. Ask me only if you are stuck for more than 5 minutes, and tell me afterwards whether I may name you in my project or should describe you instead. When you are done, you can delete the folder you cloned.

## What they run, and what they should see

The README's section [Running it from a fresh clone](README.md#running-it-from-a-fresh-clone) is the instruction. This checklist is for comparing:

| Step | Command (from the README) | They should see |
|---|---|---|
| 1. The sparse clone | `git clone --filter=blob:none --sparse …`, `cd …`, `git sparse-checkout set fall-2026/yash-s/final-project`, `cd fall-2026/yash-s/final-project` | The project folder, with only `README.md` beside it |
| 2. The tests | `python3 -B -m unittest discover -s tests -v` | `Ran 218 tests` and `OK (skipped=8)`: the 8 need the JS2–JS5 folders |
| 3. The reuse check | `python3 -B check_reuse.py` | `27 passed, 0 failed, 17 skipped`: step 5 is skipped in a partial clone |
| 4. The agent, offline | `python3 -B agent.py --offline` | `FINISHED  run offline-…  requests 2 of 14`; 76 evaluated, 36 proposed, 39 skipped, 1 escalated; "Nothing was approved" |
| 5. The review page | `python3 -B server.py --offline`, then `http://127.0.0.1:8765/` in a browser | A dashboard marked SIMULATED, listing the new proposal and `prop-cf-1`. Opening a proposal and a card works. Ctrl-C stops the server |
| 6. Optional, about 25 minutes | The README's full-run commands: add the JS2–JS5 folders, run the tests, then `python3 -B wrong_versions.py` | `Ran 218 tests` and `OK`, with nothing skipped; then `109 of 109 wrong versions caught; 0 of 0 known gaps still open` |

The offline run writes its records under `simulated/` in their clone; nothing leaves their computer, and no job board is contacted. Claude Code tested these steps on macOS only. On Windows, `python3` may be called `py`; if the tester uses Windows, I record what happened, because that path is untested.

## The record

*Mine to fill in after the run.*

| Field | Entry |
|---|---|
| Who (name, or a description if they prefer not to be named) | |
| Did they help build this project? (must be no) | |
| May I name them here? | |
| Date and time, and how long it took | |
| Machine: operating system, `python3 --version`, `git --version` | |
| A clean machine? (no earlier copy of this repository) | |
| The commit they tested | |

| Step | Ran? | Matched the README? | What they saw, if different |
|---|---|---|---|
| 1. The sparse clone | | | |
| 2. The tests | | | |
| 3. The reuse check | | | |
| 4. The agent, offline | | | |
| 5. The review page | | | |
| 6. Optional full run | | | |

**Where they got stuck** (the step, what they saw, how long, and whether I helped and what I said):

**Their feedback, in their words or close to them:**

**What I changed** (the file, what changed, the commit), and whether they ran the step again afterwards:

**What I did not change, and why:**

## If no tester is available: my own clean-clone test

*Only if nobody was available. Then I say so here, and why, and run the README myself in a new, empty folder outside my working copy, after my push. It is weaker than a stranger run: I know the project.*

From a terminal, in my home folder:

```bash
mkdir ~/fp-clean-check
cd ~/fp-clean-check
git clone --filter=blob:none --sparse https://github.com/nikbearbrown/info-7375-prompt-engineering-for-generative-ai.git
cd info-7375-prompt-engineering-for-generative-ai
git sparse-checkout set fall-2026/yash-s/final-project
cd fall-2026/yash-s/final-project
python3 -B verification/record.py clean-clone-tests -- python3 -B -m unittest discover -s tests -v
python3 -B verification/record.py clean-clone-reuse -- python3 -B check_reuse.py
python3 -B verification/record.py clean-clone-agent -- python3 -B agent.py --offline
python3 -B server.py --offline
```

Then I open `http://127.0.0.1:8765/`, look at the dashboard and one card, and stop the server with Ctrl-C. Each `record.py` line saves the output with its command, the clone's commit and the time, in that clone's `verification/results/`. To keep them as evidence, I copy those three files into `verification/results/` of my working copy and commit them. Then I write here what I saw, and every place where the README was wrong or unclear.

## Claude Code's preflight (not a stranger run)

On 2026-12-19 Claude Code ran the README's steps itself, as literally as it could, before anyone else did ([evidence.md §7](packet/evidence.md#7-the-stranger-run-preflight-the-fix-it-led-to-and-the-final-saved-runs)). It cloned my own repository, not GitHub, because nothing was pushed yet, with the README's partial and sparse options, an empty environment and Python 3.9.6, on commit `3cd00945`. **It is not a stranger run:** the same machine, the tool that built the project, and no fresh reading of the README by a person.

What it found, and what changed:

- **The tests passed:** 217, with 8 skipped.
- **`wrong_versions.py` refused to run in the sparse clone**, because 8 tests are skipped there. That is the script's own rule; the README was wrong to list it with the sparse-clone commands. The proposed README moves it to the full run, after the JS2–JS5 folders are added. That procedure ran in the same clone: 217 tests with nothing skipped, then 108 of 108 wrong versions caught (commit `3cd00945`, before WV109 existed).
- **`check_reuse.py` failed** (8 failures in step 5) instead of skipping step 5, because it did not recognize this kind of partial clone. Fixed on 2026-12-19, with a test and a planted wrong version (WV109). With the fix, the same clone gave 27 passed, 0 failed, 17 skipped.
- **The agent and the page worked** once the reuse step no longer stopped the script: a SIMULATED proposal, and the dashboard answered with SIMULATED on it.
- **The README's print-only commands worked** in the same clone: the failure cases (D1–D4 met, D5 left to my judgment), the held-out re-read (21 of 30) and the simulated shortlist. They wrote nothing.

After my commit, the preflight can be run again on the commit itself. From this folder, with no `/tmp/fp-preflight` folder present (the last two lines take about 25 minutes, and are optional):

```bash
python3 -B verification/record.py preflight-1-clone-and-tests -- env -i HOME=/tmp/fp-preflight/home PATH=/usr/bin:/bin:/usr/sbin:/sbin /bin/sh -x verification/scripts/preflight-1-clone-and-tests.sh
python3 -B verification/record.py preflight-3-reuse-agent-server -- env -i HOME=/tmp/fp-preflight/home PATH=/usr/bin:/bin:/usr/sbin:/sbin /bin/sh -x verification/scripts/preflight-3-reuse-agent-server.sh
python3 -B verification/record.py preflight-2b-full-run-with-js-folders -- env -i HOME=/tmp/fp-preflight/home PATH=/usr/bin:/bin:/usr/sbin:/sbin /bin/sh -x verification/scripts/preflight-2b-full-run-with-js-folders.sh
python3 -B verification/record.py preflight-4-full-run-print-only -- env -i HOME=/tmp/fp-preflight/home PATH=/usr/bin:/bin:/usr/sbin:/sbin /bin/sh -x verification/scripts/preflight-4-full-run-print-only.sh
```

Afterwards, delete the clone: `rm -rf /tmp/fp-preflight`.
