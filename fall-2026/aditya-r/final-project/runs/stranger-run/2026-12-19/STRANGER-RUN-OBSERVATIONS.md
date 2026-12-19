# DayThread: stranger-run observations

> **Disclosure:** Claude Code (Claude Opus 5.5, `claude-opus-5-5`) ran every command in this
> report and wrote the report. The person running the test (not a contributor to DayThread) gave the
> instructions. They typed no installation or test commands themselves. Claude Code did no
> dashboard demonstration and took no coordinator action: no snapshot, approval, refusal, deferral
> or execution. Those are left to the tester.
>
> **The same model family built the project.** The README says Claude Opus 5.5 in Claude Code wrote
> most of DayThread. Claude Code helped with this run, but it had no access to the original
> development session or its caches beyond what is noted below. Readers should weigh that overlap.

## When and where

| Field | Value |
|---|---|
| Date and time | 2026-12-19, 13:23:49 to about 13:26 EST |
| Machine | Apple M4 Pro (arm64) |
| Operating system | macOS 26.6.2 (build 25G83) |
| Git | 2.50.1 (Apple Git-155) |
| uv | 0.10.11 (Homebrew) |
| Pythons on the machine | 3.14.3 (`python3`, Homebrew), 3.13.12 (Homebrew), 3.12.13 and 3.11.15 (uv-managed), 3.10.11 (python.org), 3.9.6 (system). There is no `python3.12` on PATH. |
| Python in the project venv | 3.12.13 (uv-managed CPython) |
| Materials given | `~/Downloads/DayThread-d5ebf11c.bundle`, `~/Downloads/daythread-checker-20261218T193357Z.tar` and its `.sha256` file |
| Workspace | `~/Desktop/DayThread-Test` (empty at start) |

## Git revision

- **Cloned HEAD:** `abcb45e1067aafb7908ec21d5b0b088c5e504777` (2026-12-19 11:00:36 −0500).
- **Commit message:** "Standalone test snapshot of DayThread at
  d5ebf11cab767e04dd1e58c339f062d802c06925 (project files only)".
- **Note:** the hash in the bundle's file name (`d5ebf11c`) is the source commit the snapshot was
  taken from. It is not the cloned commit hash.

## Commands, in order

Run from `~/Desktop/DayThread-Test` unless a `cd` is shown. Read-only inspection (`cat`, `ls`,
`tar -tvf`, `grep`) is omitted except where it produced a finding.

```bash
# Phase 1: environment and clone
sw_vers; uname -m; sysctl -n machdep.cpu.brand_string; git --version
uv --version; uv python list
git clone "$HOME/Downloads/DayThread-d5ebf11c.bundle" DayThread
cd DayThread/fall-2026/aditya-r/final-project
git rev-parse HEAD
# read README.md, packet/artifact.md, STRANGER-RUN.md, start.sh, requirements.txt, scripts/model_package.py
tar -tvf ~/Downloads/daythread-checker-20261218T193357Z.tar      # listing only

# Phase 2: checksum, install, model
(cd ~/Downloads && shasum -a 256 daythread-checker-20261218T193357Z.tar)
(cd ~/Downloads && shasum -a 256 -c daythread-checker-20261218T193357Z.tar.sha256)
uv venv --python 3.12 .venv && uv pip install --python .venv/bin/python -r requirements.txt
.venv/bin/python -B scripts/model_package.py install "$HOME/Downloads/daythread-checker-20261218T193357Z.tar" \
    --sha256 e0ef44ca5c733b9f6aee8207ed285a62ea224f0ef2664fcfc5d380dd745b53f1
.venv/bin/python -B scripts/model_package.py verify

# Phase 3: tests (README commands, with -v added to count results)
.venv/bin/python -B -m unittest discover -s tests/acceptance -t . -v
.venv/bin/python -B -m unittest discover -s tests/claude -t . -v
.venv/bin/python -B -m unittest discover -s tests/unit -t . -v
.venv/bin/python -B -m unittest discover -s tests/server -t . -v

# Phase 4: dashboard (var/ did not exist, so the default database was new)
./start.sh                      # left running in the background
curl -s -o /dev/null -w '%{http_code}' http://127.0.0.1:8765/     # 200
curl -s http://127.0.0.1:8765/api/overview                         # read-only GET
open http://127.0.0.1:8765
```

Full logs: `~/Desktop/DayThread-Test/.stranger-run-log/`.

## Installation

| Step | Result | Time |
|---|---|---|
| `uv venv` + `uv pip install -r requirements.txt` | Succeeded (exit 0). 46 packages installed; torch 2.15.0, transformers 5.27.1, fastapi 0.128.0, uvicorn 0.40.0 confirmed by import | **2 s** |
| Model install (`model_package.py install`) | "installed and verified against eval/FREEZE.json" | under 1 s |
| Total, from clone to finished install | | about 30 s |

**The install time is not representative of a clean machine.** This Mac already had a uv-managed
CPython 3.12.13 and a populated uv cache. uv "Prepared 11 packages" and downloaded only one
(`kernels`, 2.2 MiB); the other 35 came from the existing cache, including PyTorch. On a truly
clean machine expect several minutes and a large download, mostly PyTorch.

## Model verification

| Check | Expected | Observed |
|---|---|---|
| Archive size | 332,062,720 bytes (README) | 332,062,720 bytes |
| Archive SHA-256 against README | `e0ef44ca…b53f1` | `e0ef44ca5c733b9f6aee8207ed285a62ea224f0ef2664fcfc5d380dd745b53f1`: **match** |
| Archive SHA-256 against `.sha256` file | — | `shasum -c`: **OK** |
| Archive members | five model files plus MANIFEST.json | exactly `MANIFEST.json`, `checker.json`, `config.json`, `model.safetensors`, `tokenizer.json`, `tokenizer_config.json` |
| `model_package.py install --sha256 …` | installed and verified | "installed and verified against eval/FREEZE.json: models/daythread-checker" |
| `model_package.py verify` | OK | "OK: matches eval/FREEZE.json" (exit 0) |
| `checker.json` | run `20261218T193357Z`, threshold 0.05 | `model_revision` `distilroberta-base@fb53ab880285+daythread-ft-20261218T193357Z`, threshold 0.05, epoch 2 |

The model was not retrained, no other model was downloaded, and the threshold was not changed. The
base model (`distilbert/distilroberta-base`) was **not** downloaded. The Hugging Face cache has no
copy of it after the run, so the packaged weights are self-contained.

## Test results

| Suite | Ran | Passed | Failed | Errors | Skipped | Time | Exit |
|---|---:|---:|---:|---:|---:|---:|---:|
| Acceptance (`tests/acceptance`) | 19 | 19 | 0 | 0 | 0 | 6.4 s | 0 |
| Claude reference (`tests/claude`) | 67 | 67 | 0 | 0 | 0 | 4.0 s | 0 |
| Unit (`tests/unit`) | 28 | 28 | 0 | 0 | 0 | 0.01 s | 0 |
| Server (`tests/server`) | 8 | 8 | 0 | 0 | 0 | 0.17 s | 0 |
| **Total** | **122** | **122** | **0** | **0** | **0** | | |

- **Matches the README.** It claims 19/19, 67/67, 28/28 and 8/8 with 0 skipped.
- **Model-dependent tests ran.** The six that need the model (five acceptance, one reference)
  loaded the installed checker; none were skipped.
- **Not run:** `python3 web/scripts/check_contrast.py`, the README's fifth "Tests" command. It is a
  WCAG contrast check, not one of the four requested suites.
- **Not run:** the held-out evaluation (`eval.final run`), as instructed. Neither were the
  development scoring and data-generation commands.

## Errors encountered and how they were resolved

- **No project errors.** Every documented command exited 0 on its first attempt.
- **Two tester-side issues, neither caused by the project:**
  1. **Shell.** The first attempt to print exit codes used bash's `PIPESTATUS`, which zsh (the macOS
     default shell) does not have, so the codes printed empty. The commands were run again without
     a pipe, and exit codes were read from `$?` (all 0).
  2. **Test counting.** Counting `... ok` lines in verbose output first gave 14 of 19 acceptance
     tests and 66 of 67 reference tests. The cause was a "Loading weights" progress bar that splits
     each model-dependent test's result line in two. Reading the log showed every test ended `ok`.
     The unittest summaries ("Ran N tests … OK") were always correct.

## Missing or unclear README instructions

1. **Archive location.** The model-install commands assume the `.tar` is in the current directory
   (`final-project/`). Nothing says to copy it there or to give its path. A downloaded file is
   normally in `~/Downloads`. The full path was passed instead; the archive was not copied.
2. **Order of install and start.** The "Install" section's first command is `./start.sh`, which
   installs and starts the server. The model section comes after it. A reader working top to bottom
   would start the dashboard without the checker (red banner, every check incomplete) and would need
   to know about **Reload checker**. `packet/artifact.md` gives the better order: venv, then model,
   then tests, then `start.sh`.
3. **Base-model download.** The README ("Hugging Face downloads it once, about 330 MB") and
   `artifact.md` ("Network access once, to … download the base model") imply a download is always
   needed. With the packaged archive (option A) none happened. It seems to apply only to retraining
   (option B), but the README does not say so.
4. **Getting Python 3.12.** The README requires Python 3.12 but does not say how to get it. Without
   uv, `start.sh` calls `python3.12`, which is not on PATH on this Mac, where `python3` is 3.14.
   uv already had 3.12 here, so this did not block the run. On a machine without uv or 3.12 it
   would.
5. **Bundle and commit hash.** The bundle name says `d5ebf11c`, but the cloned commit is `abcb45e1`
   (a "standalone test snapshot … (project files only)"). The README and STRANGER-RUN.md do not say
   which hash a tester should expect or report.
6. **Expected clean-machine install time and size.** These are not stated. `artifact.md` gives
   "about 2 GB" of disk but no time.
7. **Minor:** `start.sh` prints no notice when it skips installation because `.venv` already exists.
   That is fine here, but a broken venv would be reused silently.

## Knowledge needed beyond the README

- **The archive's path**, or that it must be placed in the project folder.
- **That the model should be installed before `./start.sh`**, or else that **Reload checker** fixes
  it afterwards (this one is in `artifact.md`, not the README).
- **How to get Python 3.12** if neither uv nor `python3.12` is installed.
- **Reading unittest output.** The Hugging Face "Loading weights" progress bars are interleaved with
  the verbose results and are harmless.

## Dashboard startup

| Check | Result |
|---|---|
| Command | `./start.sh` (default port, default database), running in the background |
| Database | `var/daythread.sqlite`, newly created. `var/` did not exist before; the overview reported 0 sessions and 0 events |
| Server log | "DayThread: http://127.0.0.1:8765", weights loaded (105/105), "Uvicorn running on http://127.0.0.1:8765" |
| Port | 8765 was free; no other port was needed |
| `GET /` | HTTP 200 |
| `GET /api/overview` | `checker.loaded: true`, `model_revision` `distilroberta-base@fb53ab880285+daythread-ft-20261218T193357Z`, `threshold: 0.05` |
| Browser | `open http://127.0.0.1:8765` succeeded (default browser). Claude Code did not see the screen, so the "Fine-tuned checker loaded" banner and the Overview view were **not visually confirmed**; the tester should check them |
| Dashboard actions | none. No check-in was run, and no proposal was snapshotted, approved, refused, deferred or executed |

## Integrity of the clone

- **Tracked files:** `git status` and `git diff` show no changes. No source, test or documentation
  file was edited.
- **Untracked files created**, all git-ignored: `.venv/`, `models/daythread-checker/` and
  `var/daythread.sqlite`. Finder `.DS_Store` files also appeared; Claude Code did not create them.
- **Upload:** nothing was pushed or uploaded.

## Not done

- **Manual steps:** none was performed by the tester, so none is reported here.
- **Template:** `STRANGER-RUN.md` was not filled in; it is the project owner's template.
- **Left for the tester:** the controlled-failure walkthrough and every coordinator decision.
