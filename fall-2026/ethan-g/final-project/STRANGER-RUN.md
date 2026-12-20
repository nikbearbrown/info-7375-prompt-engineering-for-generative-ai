# Stranger run

*Drafted by Claude Code from the stranger's report (kept in full at the end), for Ethan to check. Checked by Ethan on 2026-12-20; Akshit's name kept with Ethan's agreement.*

**Outcome:** a classmate who didn't help build DataSentry ran it from the README on Windows, a platform it had never been run on, and every step worked: setup, the data, the tests, the demo, his own live run, which met the pass line, and his own decision at the gate. Where he got stuck was setting up Windows and WSL, not DataSentry itself. The README was changed because of it (`f88ba212`).

## Who, when, and on what

- **Who:** Akshit, a classmate. He didn't help build the project.
- **When:** 2026-12-20, from about 16:05 to 16:22.
- **Machine:** Windows 11 Home (10.0.26300), WSL 2 with Ubuntu 26.04.1 LTS. No Mac.
- **Python:** 3.11.18, installed from deadsnakes, in the project's `.venv`.
- **Claude Code:** 2.1.353, installed inside Ubuntu during the run.
- **What he started from:** a fresh clone of the course repository from GitHub at `daaa4a4f`. That is a later commit by another student; it contains Ethan's push (`fd0cb47c`), and this folder is identical in both.

## How he worked

As agreed with Ethan, he gave Claude Code (the Windows version) the link and asked it to read the README and walk him through. Claude Code ran the setup, the data, the tests and the demo inside Ubuntu, through `wsl`. He did the steps it couldn't do himself: creating his Ubuntu account, installing the Linux Claude Code, and typing the gate in a plain Ubuntu window.

**One departure from the plan:** the live run was launched through his Claude Code session, not typed straight into his own terminal. That session piped the output through `tee` into a folder that didn't exist, so the shell reported "exit code 1" from `tee`, and Python's own exit code was lost. The run itself finished normally: both model calls exited 0, it printed "stopped: pass line met", and it wrote its full record. The gate was his own typing, and its record says so (`"decided_in": "a terminal, not a Claude Code session"`).

## What he ran, and what happened

| Step | Result |
|---|---|
| Clone, `python3.11 -m venv .venv`, `pip install -r requirements.txt` | Worked as written; every pinned version installed |
| `setup_data.py` | "15 of 15 match their recorded hashes", in about 60 s |
| `./run_tests.sh` | "Ran 353 tests … OK (skipped=1)", in 4 min 25 s |
| `./run_demo.sh` | All four sections as expected: the replay gave the same checks (`01d00034`), 18/18 on both seeds and October 5/5; "the approval still counts"; June 5/5 with 0 good rows flagged. About 7 s |
| **His live run**, `datasentry.run --label my-run` | Met the pass line in round 1: 18/18 on both seeds, 0 good rows flagged, yellow October 5/5 with the clean copy passing. 2 of 4 model calls (planner 18 s, writer 36 s), 7 untraced thresholds. About 4 minutes, 3 of them the pause, which he let run out |
| **The gate**, typed by him | He approved, with the reason "Defects are caught", and typed back the checks' sha prefix `8d645418`. The view was saved at 16:21:29 and the decision recorded at 16:22:02 |
| `gate --verify` on his approval | "the approval still counts" |

His run and approval stay in his own clone; none of it is part of this repository.

## Where he got stuck

1. **WSL had no Linux installed yet.** WSL 2 was on but had no distribution. Claude Code ran `wsl --install -d Ubuntu --no-launch`, which needed no restart. He then had to open Ubuntu once himself to create a Linux username and password, which Claude Code can't do. The README said to run `wsl --install` and restart.
2. **Ubuntu 26.04 ships Python 3.14, not 3.11.** The README's deadsnakes step was needed, and it worked on 26.04.
3. **The biggest snag: the Windows Claude Code was hiding inside WSL.** WSL adds the Windows PATH to Linux, so before anything was installed in Ubuntu, `command -v claude` there pointed at his Windows Claude Code (an older version, 2.1.316, under `/mnt/c/...`). His Claude Code read `find_claude()` in `datasentry/run.py`, saw that it uses `shutil.which("claude")`, and warned that the live run would have started the Windows program with Linux paths for its tool servers, which would probably break. That wasn't tested, so how it would fail is unknown. He installed the Linux Claude Code himself with `curl -fsSL https://claude.ai/install.sh | bash`, opened a new Ubuntu window, and `command -v claude` then showed `~/.local/bin/claude`. **The README didn't mention this,** and he suggested a one-line note.
4. **The tests took 4 min 25 s, not "about a minute",** on a 16-core laptop under WSL. Their output is full of "stop point … / stopped: pass line met / record: /tmp/…" lines from the test fixtures, so the final `OK (skipped=1)` was easy to miss, and for a while he wasn't sure whether it had hung.
5. **The live run went through Claude Code,** as described above.
6. **Minor, and not the project:** the top of the demo's output didn't show in Claude Code's view. Rerunning it into a file showed all of it.

## What he didn't try

The green table; `datasentry.final` (the README says June would be refused, and green October needs a green approval); `datasentry.report`; stopping a run with `STOP`; `plant_five.py`, so the one skipped test stayed skipped; a Mac; and reading the documents beyond the README.

## What was changed

**Because of his run** (`f88ba212`, README only; no code, tests or records changed):

| His finding | Change |
|---|---|
| The Windows Claude Code hidden inside WSL (3) | Install Claude Code inside Ubuntu for live runs, and check that `command -v claude` shows a Linux path, not one starting `/mnt/c/`. His suggested note |
| No Linux installed, and the account step (1) | `wsl --install -d Ubuntu` when WSL has no Linux yet, restart only if asked, and the first launch asks you to create a Linux username and password yourself |
| Python 3.14 on Ubuntu 26.04 (2) | Newer Ubuntu releases don't include 3.11, so the deadsnakes step is needed there; it works on 26.04 |
| The tests' time and output (4) | "1 to 5 minutes", the fixture lines are normal, and the last lines should read "Ran 353 tests" and "OK (skipped=1)" |
| The live run launched through Claude Code (5) | Type the live run and the gate yourself, and why: the pause waits for your keyboard, and the gate refuses inside Claude Code |
| — | "Tested on" now includes Windows 11 with WSL 2 and Ubuntu 26.04, by this run |

**Not changed:** the demo output being cut off was Claude Code's own display, not the project.

**Before his run** (not because of it): Claude Code added two things to the README from its own reading, so they shouldn't be credited to this run:

- what the live run prints and what the gate asks (`4aece5a7`);
- the platforms, Windows through WSL, how to get Python 3.11, and `.gitattributes`, which stops line endings from being converted (`a3e3c1cc`).

## What this run does and doesn't show

- **It shows** that someone who didn't build DataSentry could get from the README to a live run and a gate decision on a platform it had never been run on, and that the WSL instructions work.
- **It doesn't show** a person following the README unaided: Claude Code read the README and ran most of the first part. The live run was launched through Claude Code, not typed by him. He didn't use a Mac, and he didn't read the documents beyond the README.
- **Earlier clean-clone checks,** not stranger runs: Claude Code followed the README in three fresh clones on Ethan's Mac (the first found the planted-copies problem fixed in `efb5dc29`), and once more from a GitHub clone after the push.

---

## Appendix: the stranger's report, as he sent it

# Stranger run report: DataSentry (INFO 7375 final project)

**Who:** Akshit, a classmate. I didn't help build the project.
**Date:** 2026-12-20
**Machine:** Windows 11 Home (10.0.26300), WSL 2 with Ubuntu 26.04.1 LTS (no Mac)
**Python:** 3.11.18 (deadsnakes, in `.venv`)
**Claude Code (inside Ubuntu):** 2.1.353
**Repo commit:** `daaa4a4f`
**How I worked:** I gave Claude Code (the Windows version) the link and asked it to read the README and walk me through. It ran Part 1 inside Ubuntu through `wsl`. I did the parts it couldn't do.

**Outcome:** every step worked. The live run met the pass line in round 1, and I approved it at the gate. The problems were all about setting up on Windows/WSL, not about DataSentry.

---

## 1. What I ran and what it printed

**Setup.** The README's commands worked as written:
```
git clone https://github.com/nikbearbrown/info-7375-prompt-engineering-for-generative-ai.git
cd info-7375-prompt-engineering-for-generative-ai/fall-2026/ethan-g/final-project
python3.11 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
```
The pip install had no errors, and every pinned version installed. The only extra output was a "new pip available" notice.

**`.venv/bin/python setup_data.py`.** It took about 60 s and nothing was blocked. The end of the output:
```
ok    approved run 2026-12-18_043719_yellow-v2-2, planted copies for seed 25
ok    approved run 2026-12-18_043719_yellow-v2-2, planted copies for seed 99

15 of 15 match their recorded hashes
```

**`./run_tests.sh`:**
```
Ran 353 tests in 261.470s

OK (skipped=1)
```
It took 4 min 25 s in total.

**`./run_demo.sh`.** It took about 7 s. Full output:
```
── 1. replaying runs/2026-12-18_043719_yellow-v2-2 (no model calls; recorded replies in place of Claude)
stop point: /tmp/tmp.lCzTbEvuv4/.../stop-point.json  (create STOP in ... to stop the run)
stopped: pass line met
record: /tmp/tmp.lCzTbEvuv4/2026-12-20_160516_fixture-of-2026-12-18_043719_yellow-v2-2/
   development: {'25': '18/18', '99': '18/18'}; good rows flagged: 0
   yellow October (rebuilt), before the gate: {'set': 'yellow-2026-10-v2', 'caught': '5/5', 'clean_pass': True}
   the same checks as the recorded run: yes (01d00034)

── 2. does Ethan's approval of that run still count?
the approval still counts

── 3. June 2026, version 2's unseen month, scored once with the approved checks
   5/5 defect types caught; clean copy passes (0 good rows flagged); scored 2026-12-18T04:47:22-05:00
   every run and decision: results/run-report.md

── 4. yourself, in your own terminal, with a Claude Code login:
   .venv/bin/python -m datasentry.run --label my-run
   .venv/bin/python -m datasentry.gate runs/<the run's folder>
```

**Live run: `.venv/bin/python -m datasentry.run --label my-run`.** The record is in `runs/2026-12-20_161419_my-run/`. It took about 4 minutes, 3 of them the pause.

| | |
|---|---|
| Planner (claude-sonnet-5-5) | 18 s, exit 0; 18 plantings across 5 columns and 6 kinds of problem; the plan check accepted it |
| Writer round 1 (claude-opus-5-5) | 36 s, exit 0; checks sha256 `8d645418…` |
| Development copies | 18/18 caught (seed 25), 18/18 caught (seed 99), 0 good rows flagged |
| Yellow October 2026 (seed 3026) | 5/5 caught, clean copy passed |
| Citations | 7 untraced, 0 with problems |
| Model calls | 2 of 4 |
| Stop reason | `stopped: pass line met` |

**Gate: `.venv/bin/python -m datasentry.gate runs/2026-12-20_161419_my-run`.** I typed this myself in a plain Ubuntu window. The end of the screen:
```
(this view is saved as runs/2026-12-20_161419_my-run/gate/view-2026-12-20_162129.md)

Decision (approve / refuse / defer): approve
Your reason, in your own words: Defects are caught
Type the first 8 characters of the checks' sha256 (8d645418) to confirm: 8d645418
recorded: approve for 2026-12-20_161419_my-run in .../approved/gate-log.jsonl
```

**Checking the approval: `.venv/bin/python -m datasentry.gate --verify approved/2026-12-20_161419_my-run/approval.json`:**
```
the approval still counts
```
The gate-log line includes `"decided_in": "a terminal, not a Claude Code session"`.

---

## 2. Where I got stuck or confused

1. **No Linux was installed yet.** WSL was turned on (version 2) but had no distribution. Claude Code ran `wsl --install -d Ubuntu --no-launch`, which needed no restart. I then had to open Ubuntu once myself to create a Linux username and password, because Claude Code can't do that step.

2. **Ubuntu 26.04 doesn't include Python 3.11.** The fresh install came with Python 3.14.4. The README's deadsnakes step was needed, and it worked: deadsnakes supports 26.04 ("resolute"). Claude Code ran it as root through `wsl -u root`, so I didn't type a sudo password.

3. **Biggest snag: the Windows Claude Code was hiding inside WSL.** WSL adds the Windows PATH to Linux. Before I installed anything in Ubuntu, `command -v claude` there already pointed at my Windows install (`/mnt/c/Users/.../AppData/Roaming/npm/claude`, version 2.1.316, older than the versions you tested). Claude Code read `datasentry/run.py`, saw that `find_claude()` uses `shutil.which("claude")`, and warned me that the live run would have started that Windows program and handed it Linux paths for its tool servers, which would probably break. I didn't test that, so I don't know exactly how it would fail. Claude Code tried to install the Linux version for me, but its own permission check blocked that. I installed it myself with `curl -fsSL https://claude.ai/install.sh | bash`, opened a new Ubuntu window, and then `command -v claude` showed `~/.local/bin/claude`. **The README doesn't mention this.** A one-line WSL note would help: "check that `command -v claude` shows a Linux path, not `/mnt/c/...`".

4. **The tests took over 4 minutes, not "about one minute".** It was 4 min 25 s on a 16-core laptop under WSL. The output is also full of "stop point … / stopped: pass line met / record: /tmp/…" lines from test fixtures, so the final `OK (skipped=1)` is easy to miss, and for a while I wasn't sure whether it had hung.

5. **I didn't start the live run quite as you asked.** It was launched through a Claude Code session, not typed straight into my own terminal. That session piped the output through `tee` into a folder that didn't exist, so the shell reported "exit code 1" from `tee` and Python's real exit code was lost. The run itself finished normally: both calls exited 0, it printed "stopped: pass line met", and it wrote its full record. The gate I did type myself in a plain terminal.

6. Minor, and not your project: the top of the demo's output didn't show in Claude Code's view. Rerunning it into a file showed all of it, as pasted above.

---

## 3. My gate decision

- **Decision:** approve
- **Reason:** "Defects are caught"
- Confirmed with the sha256 prefix `8d645418`. The "did October influence you" question didn't come up, because I approved.
- For timing: the gate view was saved at 16:21:29 and the decision was recorded at 16:22:02.

---

## 4. What I didn't try

- The green table (`datasentry.run --table green`).
- `datasentry.final`. The README says June 2026 would be refused because it was already scored once, and green October needs a green approval.
- `datasentry.report` (regenerating `results/run-report.md`).
- Stopping a run with a `STOP` file. I just let the 3-minute pause run out.
- `plant_five.py`, so the one skipped test stayed skipped.
- A Mac. I only used Windows/WSL.
- I didn't read CONTRACT.md, SIGNOFF.md, DRIVERS-SEAT.md or the other docs beyond the README.
