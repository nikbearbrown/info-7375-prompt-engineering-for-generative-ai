# STRANGER-RUN — DayThread final project

**Status: one stranger run, 2026-12-19, on a second Mac.** Compiled by Claude (Opus 5.5, in
Aditya's development session) from the evidence Aditya supplied. Every claim below cites a file in
[runs/stranger-run/2026-12-19/](runs/stranger-run/2026-12-19/INDEX.md). Where the evidence is
silent, Aditya stated the facts on 2026-12-20, and they are sourced to him. "Aditya's note" at the end is
his (narrowed on 2026-12-20 at his instruction, R2-10).

The brief asks for "someone who did not help build it (a classmate, a friend, or a TA)" to run the
project "from your README on a clean machine", and for a record of "who it was, what they did,
where they got stuck, and what you changed".

> **Disclosure: who did what in this run.**
>
> - **Claude Code did the installation and the automated tests** on the tester's machine. That was
>   a separate session (Claude Opus 5.5, `claude-opus-5-5`), not the development session. It ran
>   every install, checksum, test and server-start command, and it wrote
>   [STRANGER-RUN-OBSERVATIONS.md](runs/stranger-run/2026-12-19/STRANGER-RUN-OBSERVATIONS.md). Its
>   report says the tester "typed no installation or test commands themselves".
> - **The tester did the dashboard workflow by hand.** That session "did no dashboard demonstration
>   and took no coordinator action". By Aditya's account the tester then did the controlled failure
>   and the reviewed recovery in the browser. The audit trail records those actions and the typed
>   reviewer label, but it cannot show who clicked.
> - **Same model family.** Claude Opus 5.5 wrote most of DayThread, so the agent that followed the
>   README is the same model family that wrote it. A person following the README by hand may hit
>   problems an agent works around. Chapter 15's warning applies: shared context is not
>   independence.
> - **Not an uncached install.** The tester's Mac already had a uv-managed Python 3.12.13 and a
>   populated uv cache. Only one package was downloaded; the other 35 came from that cache, PyTorch
>   among them. This run does not show how long a clean machine takes.

## Who ran it

| Field                                     | Value                                                                                                                                                                         | Source                                                                                                                                                                          |
| ----------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Name and relationship                     | **Kshitij**, a friend of Aditya                                                                                                                                               | Aditya, 2026-12-19                                                                                                                                                              |
| Did he help build it?                     | **No.** "He did not contribute to building DayThread."                                                                                                                        | Aditya, 2026-12-19                                                                                                                                                              |
| Date and time                             | 2026-12-19. Diagnostic 13:18:16 EST; automated phase 13:23:49 to about 13:26 EST; dashboard workflow 13:41:30 to 13:51:14 EST (18:41:30Z to 18:51:14Z)                        | terminal in screenshot 03; observations report; [01](runs/stranger-run/2026-12-19/01-installation-tests.png); audit trail [07](runs/stranger-run/2026-12-19/07-audit-trail.png) |
| Machine                                   | "Kshitij's MacBook Pro", hardware model Mac16,8, Apple M4 Pro, arm64                                                                                                          | terminal in screenshot 03; report                                                                                                                                               |
| Operating system                          | macOS 26.6.2 (build 25G83)                                                                                                                                                    | report; terminal                                                                                                                                                                |
| Python                                    | Project `.venv`: CPython 3.12.13 (uv-managed). Also on the machine: 3.14.3 (`python3`), 3.13.12, 3.11.15, 3.10.11, 3.9.6. **No `python3.12` on PATH.** uv 0.10.11; Git 2.50.1 | report                                                                                                                                                                          |
| What he was given                         | `DayThread-d5ebf11c.bundle` (a Git bundle), `daythread-checker-20261218T193357Z.tar` and its `.sha256` file, all in `~/Downloads`                                             | report, "Materials given"                                                                                                                                                       |
| How the files reached him                 | Aditya shared the files to Kshitij by uploading them on Google drive and then inviting Kshitij to access them                                                                 | Aditya, 2026-12-20 |
| Was Aditya present? Did he help?          | Aditya was not present when Kshitij did the testing. Kshitij shared the evidence with Aditya after independently testing it on his system                                     | Aditya, 2026-12-20 |
| Who wrote the prompt given to Claude Code | Kshitij wrote the prompt for Claude Code                                                                                                                                      | Aditya, 2026-12-20. Screenshot [01](runs/stranger-run/2026-12-19/01-installation-tests.png) shows that the prompt existed, not who wrote it |

## Which revision he ran: `d5ebf11c` and `abcb45e1`

- **The source commit is `d5ebf11cab767e04dd1e58c339f062d802c06925`.** It is on branch
  `aditya-r/final-project` in the development repository, and it is the commit named in the
  bundle's file name.
- **The cloned commit is `abcb45e1067aafb7908ec21d5b0b088c5e504777`** (2026-12-19 11:00:36 −0500).
  Its message reads "Standalone test snapshot of DayThread at
  d5ebf11cab767e04dd1e58c339f062d802c06925 (project files only)". Cloning the bundle produced it as
  `HEAD`. The project sits at the same path, `fall-2026/aditya-r/final-project`.
- **How they relate.** `abcb45e1` is a separate snapshot commit that records the project files of
  `d5ebf11c`. It is not a descendant of `d5ebf11c`, and it does not appear in the development
  repository's history. So the two hashes differ even though the project files are meant to be the
  same.
- **Verified on 2026-12-20 (Claude, development machine).** The bundle, downloaded from the public
  Drive folder (SHA-256 `6d758efb…cf5d`), clones to `abcb45e1`. Its `fall-2026/aditya-r/final-project`
  tree hash equals `d5ebf11c`'s (`29f6690d6637f5a7c7263ac0a35bb607ea316a87`), so the tester ran
  exactly `d5ebf11c`'s project files ([VERIFICATION.md](VERIFICATION.md) V-19). Until then the claim
  rested on the commit message alone.
- **What changed after.** The README changes made in response to this run are in a later commit.
  Kshitij's run tested `d5ebf11c`'s files, not the corrected README.

## What happened, in order

### Pre-installation diagnostic (13:18:16 EST), not an application failure

A block of `echo` commands was pasted into Kshitij's terminal, at his home folder (`~`), before
any clone existed. It is visible on the right of screenshots
[03](runs/stranger-run/2026-12-19/03-controlled-failure.png),
[04a](runs/stranger-run/2026-12-19/04a.png), [04b](runs/stranger-run/2026-12-19/04b.png) and
[06](runs/stranger-run/2026-12-19/06-successful-recovery.png). Its output:

```text
Computer Name: Kshitij's MacBook Pro
Hardware Model: Mac16,8
Processor: Apple M4 Pro
macOS Version: 26.6.2
zsh: no such file or directory: .venv/bin/python
Python Version:
fatal: not a git repository (or any of the parent directories): .git
Git Revision:
Date and Time: Sat Dec 19 13:18:16 EST 2026
Server Status:
HTTP 000
```

The three empty or error lines are expected for that place and time:

- there was no `.venv` in the home folder;
- the home folder is not a Git repository;
- no server was running yet, so `curl` got no answer (HTTP 000).

They are not DayThread failures. Who typed the block is not shown.

### Phase A: installation and automated tests, run by Claude Code (13:23:49 to about 13:26 EST)

Commands, copied from the report:

```bash
git clone "$HOME/Downloads/DayThread-d5ebf11c.bundle" DayThread
cd DayThread/fall-2026/aditya-r/final-project
git rev-parse HEAD                     # abcb45e1067aafb7908ec21d5b0b088c5e504777
(cd ~/Downloads && shasum -a 256 daythread-checker-20261218T193357Z.tar)
(cd ~/Downloads && shasum -a 256 -c daythread-checker-20261218T193357Z.tar.sha256)
uv venv --python 3.12 .venv && uv pip install --python .venv/bin/python -r requirements.txt
.venv/bin/python -B scripts/model_package.py install "$HOME/Downloads/daythread-checker-20261218T193357Z.tar" \
    --sha256 e0ef44ca5c733b9f6aee8207ed285a62ea224f0ef2664fcfc5d380dd745b53f1
.venv/bin/python -B scripts/model_package.py verify
.venv/bin/python -B -m unittest discover -s tests/acceptance -t . -v
.venv/bin/python -B -m unittest discover -s tests/claude -t . -v
.venv/bin/python -B -m unittest discover -s tests/unit -t . -v
.venv/bin/python -B -m unittest discover -s tests/server -t . -v
./start.sh
curl -s -o /dev/null -w '%{http_code}' http://127.0.0.1:8765/     # 200
curl -s http://127.0.0.1:8765/api/overview
open http://127.0.0.1:8765
```

**Installation.**

- `uv venv` plus `uv pip install` exited 0 in 2 s: 46 packages, with torch 2.15.0, transformers
  5.27.1, fastapi 0.128.0 and uvicorn 0.40.0 confirmed by import.
- Only one package (`kernels`, 2.2 MiB) was downloaded; the rest came from the uv cache.
- About 30 s from clone to finished install.

**Model checksum.**

| Check      | Result                                                                                                                 |
| ---------- | ---------------------------------------------------------------------------------------------------------------------- |
| Size       | 332,062,720 bytes, as the README states                                                                                |
| SHA-256    | `e0ef44ca5c733b9f6aee8207ed285a62ea224f0ef2664fcfc5d380dd745b53f1`, matching the README; `shasum -c` OK                |
| Members    | exactly `MANIFEST.json`, `checker.json`, `config.json`, `model.safetensors`, `tokenizer.json`, `tokenizer_config.json` |
| Install    | "installed and verified against eval/FREEZE.json"                                                                      |
| Verify     | "OK: matches eval/FREEZE.json"                                                                                         |
| Checker    | `distilroberta-base@fb53ab880285+daythread-ft-20261218T193357Z`, threshold 0.05, epoch 2                               |
| Base model | not downloaded; the Hugging Face cache had no copy after the run                                                       |

**Tests: 122 of 122 passed.**

| Suite                 |     Ran |  Passed | Failed | Errors | Skipped |   Time |
| --------------------- | ------: | ------: | -----: | -----: | ------: | -----: |
| Acceptance (Aditya's) |      19 |      19 |      0 |      0 |       0 |  6.4 s |
| Claude reference      |      67 |      67 |      0 |      0 |       0 |  4.0 s |
| Unit                  |      28 |      28 |      0 |      0 |       0 | 0.01 s |
| Server                |       8 |       8 |      0 |      0 |       0 | 0.17 s |
| **Total**             | **122** | **122** |  **0** |  **0** |   **0** |        |

- The six model-dependent tests loaded the installed checker; none was skipped.
- Not run: `web/scripts/check_contrast.py` (the README's fifth test command) and every evaluation
  or data command. The held-out evaluation was never run.

**Dashboard startup.**

- `./start.sh` printed "DayThread: http://127.0.0.1:8765" and loaded the weights.
- `GET /` returned 200. `/api/overview` reported `checker.loaded: true`, the revision above and
  threshold 0.05.
- The database `var/daythread.sqlite` was new, with 0 sessions and 0 events.

**Two tester-side slips, both resolved by the agent.**

1. A first attempt to print exit codes used bash's `PIPESTATUS`, which zsh does not have.
2. Counting `ok` lines in verbose output first gave 14 of 19 and 66 of 67. A "Loading weights"
   progress bar had split those result lines. The unittest summaries were correct throughout.

Neither was a project error. Every documented command exited 0 at the first attempt.

### Phase B: controlled failure and reviewed recovery, by hand in the dashboard (18:41:30Z to 18:51:14Z)

Screenshot [02](runs/stranger-run/2026-12-19/02-dashboard-overview.png) shows the Overview before
any action, in Kshitij's browser. It reads "Fine-tuned checker loaded" (revision
`…daythread-ft-20261218T193357Z`, threshold 0.05) and shows 0 sessions, 0 receipts and 0 events.
This confirms the banner that phase A "did not visually confirm".

The steps below follow [packet/artifact.md](packet/artifact.md), "The controlled failure and the
reviewed recovery". Each row cites the audit-trail event (screenshot
[07](runs/stranger-run/2026-12-19/07-audit-trail.png), transcribed in the
[index](runs/stranger-run/2026-12-19/INDEX.md)).

| Step                             | Expected (artifact.md)                                                                                         | Observed                                                                                                                                                                                                                                                                      | Evidence                                                                                             |
| -------------------------------- | -------------------------------------------------------------------------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------- |
| 1. Run the forced omission       | full summary → `fall`; damaged summary → no concern; raw sentence ≈ 0.9998 ≥ 0.05, flagged, no rule, `concern` | full → `fall`; damaged → "no concern surfaced"; raw: report complete, score shown as 1.000 vs 0.050, "model flagged it", rules none, final `concern`; session `lab-aaa354ca`. Events 1–5 at 18:41:30Z: 3 turns, `obs-0001`, `ri-0001` (fall), `prop-0001` v1, checks complete | [03](runs/stranger-run/2026-12-19/03-controlled-failure.png), events 1–5                             |
| 2. Request snapshot              | quote, checks, exact `prop-0001`, expiry, digest, `req-0001`                                                   | `schedule_follow_up` → `internal:care-team-queue`, `due_day` 2026-11-03; expires 2026-12-20T18:41:30Z (24 h); digest `59cbc4db…79011`; `req-0001` at 18:42:53Z                                                                                                                | [04a](runs/stranger-run/2026-12-19/04a.png), [04b](runs/stranger-run/2026-12-19/04b.png), event 6    |
| 3. Human approval                | `dec-0001` bound to `req-0001`                                                                                 | "Recorded approve as dec-0001, bound to request req-0001"; reviewer label "Independent Tester (fictional coordinator)"; same digest                                                                                                                                           | [04a](runs/stranger-run/2026-12-19/04a.png), event 7 (18:43:46Z)                                     |
| 4. Material revision             | `prop-0002`; `prop-0001` superseded                                                                            | `proposal_revised` `prop-0002`, supersedes `prop-0001`, version 2. After the revision the form showed Due day 2026-12-19. The event does not record which field changed                                                                                                       | [05](runs/stranger-run/2026-12-19/05-superseded-approval.png), event 8 (18:46:32Z)                   |
| 5. Execute old proposal          | refused `superseded_proposal`, no receipt                                                                      | "Executor refused prop-0001: superseded_proposal (no receipt written)"; item back to `pending`; decisions disabled until a new snapshot is displayed                                                                                                                          | [05](runs/stranger-run/2026-12-19/05-superseded-approval.png), event 9 (18:46:39Z)                   |
| (extra) Execute before approving | not in the script                                                                                              | `req-0002` requested (digest `b798fd91…0eb33`), then execute → refused `no_decision`                                                                                                                                                                                          | events 10 (18:48:11Z), 11 (18:48:35Z)                                                                |
| 6. Fresh approval, execute       | `req-0002`, `dec-0002`, `rcpt-0001` simulated                                                                  | `dec-0002` approve bound to `req-0002` and its digest; "Executed prop-0002: local simulated receipt rcpt-0001 (nothing was sent)"; `receipt_written` `simulated: true`                                                                                                        | [06](runs/stranger-run/2026-12-19/06-successful-recovery.png), events 12 (18:49:22Z), 13 (18:49:29Z) |
| 7. Execute again                 | refused `already_executed`                                                                                     | `execution_refused` `prop-0002`, `already_executed`                                                                                                                                                                                                                           | event 14 (18:51:14Z)                                                                                 |
| 8. Audit trail                   | every step, including refusals                                                                                 | 14 events, three refusals, one simulated receipt                                                                                                                                                                                                                              | [07](runs/stranger-run/2026-12-19/07-audit-trail.png)                                                |

- **Three refusals in the run:** `superseded_proposal`, `no_decision` and `already_executed`.
- **One simulated receipt:** `rcpt-0001`, and nothing was sent.
- **The reviewer is a typed, unauthenticated label.** The records show that someone using that
  browser chose these actions. That it was Kshitij rests on Aditya's account.

## Where he got stuck: the seven README observations

All seven come from the phase A report. Nothing blocked the run, because the agent found its own
way past each gap: it passed the archive's full path, read `packet/artifact.md` for the order, and
used uv's Python 3.12. A person following the README by hand could have been stopped by items 1,
2 and 4.

| #   | Observation (report, "Missing or unclear README instructions")                                                                     | Hidden knowledge needed                            | Change made after the run                                                                                                                                                                      |
| --- | ---------------------------------------------------------------------------------------------------------------------------------- | -------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 1   | The install commands assume the `.tar` is in `final-project/`; nothing says where to put it or to pass its path                    | the archive's path                                 | README now passes the archive by its path in `~/Downloads`, with an `ARCHIVE=` variable                                                                                                        |
| 2   | The Install section's first command is `./start.sh`, before the model section; top-to-bottom gives a dashboard without the checker | install the model first, or use **Reload checker** | README "Install and run" puts venv → model → tests → `start.sh` in that order and names **Reload checker**                                                                                     |
| 3   | The README says Hugging Face downloads the base model "once, about 330 MB"; with the packaged archive nothing was downloaded       | the base model is only for retraining              | README and artifact.md now say when the base model is needed: retraining, `eval.score` and `eval.final`. Not for the app, the tests or the packaged checker                                    |
| 4   | Python 3.12 is required but not how to get it; `start.sh` calls `python3.12`, which was not on PATH                                | how to install 3.12                                | README "Prerequisites": `brew install uv` then `uv python install 3.12`, or `brew install python@3.12`, or the python.org installer; `start.sh` now stops with that advice if it finds neither |
| 5   | The bundle says `d5ebf11c`; the clone says `abcb45e1`; which to report?                                                            | the snapshot relationship                          | README "Git bundle and snapshot commit" explains it and gives a command to compare the trees                                                                                                   |
| 6   | No clean-machine install time or size                                                                                              | resources                                          | README "Resources" gives sizes measured on the development machine and says plainly that clean-machine time and download size were not measured                                                |
| 7   | `start.sh` reuses an existing `.venv` silently                                                                                     | —                                                  | `start.sh` now prints that it is reusing `.venv` and how to rebuild it, and warns when no checker is installed                                                                                 |

## What was changed afterwards, and how it was rechecked

The changes above are in the commit recorded in [VERIFICATION.md](VERIFICATION.md) V-17. They
were rechecked by Claude on the development machine, from a fresh extraction of that commit,
following the corrected README top to bottom (V-17). **That recheck is Claude's, not Kshitij's.**
It reused this machine's caches. Nobody has rerun the corrected README on a clean machine.

## What persisted after the changes

- No human has followed the README by hand on a clean machine. The install was done by an agent,
  with a warm cache.
- Clean-machine install time and download size are still unmeasured.
- Only macOS on Apple Silicon has been tried: Aditya's M3 Pro and Kshitij's M4 Pro. Linux and
  Windows have not.
- The tester's database, server log and phase A logs stayed on his machine. Phase B rests on the
  screenshots.
- The model archive is distributed outside Git, in Aditya's Google Drive folder. Since 2026-12-20 the
  folder is public to anyone with the link, so a grader needs no invitation.

## Aditya's note

_Narrowed on 2026-12-20 at Aditya's instruction after R2-10. His original wording is in commit `128beca9`._

On a second Mac with a warm package cache, an agent (Claude Code) completed the installation and the
122 tests, and Kshitij completed the controlled failure and the reviewed recovery by hand. The
application worked as expected in that run. A by-hand installation on a clean machine remains untested.
