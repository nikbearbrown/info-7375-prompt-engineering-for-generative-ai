# Stranger run

## Who ran it

**Nobody who did not help build it.** I could not find a classmate or friend to run it before the deadline. As the brief allows, I tested from a clean clone myself, on my own Windows 11 machine, following the README. The machine was not clean: Python 3.14.2 and git were already installed.

## What I did (2026-12-20, about 01:50 UTC)

Claude gave me the commands. I typed them in my own PowerShell:

1. `cd $env:USERPROFILE\Desktop; git clone "C:\neu is\26fall\INFO7375\final-project" final-project-fresh-test; cd final-project-fresh-test`
2. `$env:PYTHONUTF8="1"; $env:PYTHONDONTWRITEBYTECODE="1"; python -m unittest discover -s tests`
3. `python -m agent.final run --run demo --fixture fixtures/demo; python -m agent.final check --run demo`

## Where I got stuck

| # | What happened | What I saw |
|---|---|---|
| S1 | step 1 failed: `cd : Cannot find path '…\Desktop' because it does not exist`. The clone then ran in `C:\Windows` and failed: `could not create work tree dir … Permission denied` | my Desktop is not at `%USERPROFILE%\Desktop` (it is under OneDrive). The command assumed a folder that does not exist |
| S2 | after cloning into `C:\neu is\26fall\INFO7375\final-project-fresh-test` instead, step 2 printed many red-looking `ResourceWarning` lines before the result | they come from the older JS2–JS4 tests; the end said `Ran 192 tests … OK` |
| S3 | step 3 printed `memory v6`, not v1, in a "fresh" clone | the synthetic demo's memory (`runs/final-state-fixture/`) was committed, so a clone started from my state |

**Results**
- Step 2: `Ran 192 tests in 5.770s`, `OK`.
- Step 3: exit finished, 9 proposed, then `check` → `"verdict": "REFUSED"` with the three P4 reasons (allow-list, synthetic, the `smtp` board not read). That is what the README says should happen.

## What I changed

- S1: the README now says to clone into any writable folder and not to assume `Desktop`.
- S2: the README now says the ResourceWarning lines are expected and to look for `OK`.
- S3: `runs/final-state-fixture/` is no longer committed (git-ignored). A fresh clone's demo starts at memory v1.
- **Found by Claude, not by me:** a clone of the GitHub folder, which leaves out the large files, failed 1 test (`test_mcp_server`), because it needs `data/postings.jsonl`. That file (10 MB) is now uploaded to GitHub too; see `runs/LARGE-FILES.md`.

## What this does not show

- That it runs on a machine without my Python, or on macOS or Linux.
- That someone who has never seen the project understands the README. I had help from Claude at every step.
- That the live run works on another network: steps 1–3 are offline.
