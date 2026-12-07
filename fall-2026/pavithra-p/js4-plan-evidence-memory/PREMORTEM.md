# Premortem: the shared memory

Pavithra Prasad · INFO 7375 · JS4 · written 2026-11-30, after the plan (`0cbad1d`) and before any agent code or run. The failure has not been triggered yet; the result goes in section 4 after it is.

## 1. The failure I chose

A watcher is killed in the middle of saving the shared memory: after it has written its new version to a temporary file, and before that file gets its version name (`memory/state.v<n+1>.json`). It is like pulling the plug in the middle of a save.

I chose this one (option b of three that Claude Code offered: a stale write, a crash in the middle of a write, and a watcher passing its deadline before the write) because ChatGPT's re-check asked what happens if a process crashes during a write (`review/review-2b-chatgpt-recheck-2026-11-30.md`), and PLAN.md section 7 now claims an answer.

## 2. My prediction

In my words: "I think the notebook stays safe"

## 3. How "safe" will be tested

Claude Code wrote these from PLAN.md section 7, so that my prediction can be checked by a test and not by opinion. Safe means all five hold after the kill:

1. There is no `state.v<n+1>.json` (no half version).
2. The highest version is still n, and its sha256 is the same as before the kill.
3. The next read of memory (step S1) uses version n and passes its edge condition (PLAN.md section 3).
4. The temporary file is left behind in `memory/`, and nothing reads it as memory.
5. The killed watcher has no "committed" exit file, so the summary step cannot count its changes as saved.

If any of the five fails, my prediction was wrong, and section 4 will say so.

How it will be triggered: a real watcher process, run on a copy of memory (never the real `memory/`), with a test-only pause between writing the temporary file and linking it to its version name. The trigger script sends SIGKILL during that pause. The run will be labelled TRIGGERED ON PURPOSE.

Not covered: losing power. A killed process is not a power cut, and whether a file written just before a power cut survives also depends on the disk. I will not claim that case.

## 4. What happened

Triggered on 2026-12-05 at 23:19:47 UTC by `python3 scripts/trigger_premortem.py --replay runs/20261205T231819Z`, run `20261205T231947Z-premortem`. TRIGGERED ON PURPOSE. The trigger script and the pause hook were in build commit `e2f2551`, after this premortem (`e6e3c53`).

What ran: the script copied memory versions 1 to 3 into `runs/20261205T231947Z-premortem/memory-copy/`. It started a real watcher B process on that copy, reading its board lists from the saved Day 1 run (REPLAY, no network) and with no Claude calls. The watcher read version 3, built its changes, wrote its new version to the temporary file `.tmp-B-86221-2e485816`, and paused before the link. The script then sent SIGKILL. The process ended with code -9.

| Condition | Result |
|---|---|
| 1. no `state.v4.json` | PASS: versions after the kill were 1, 2, 3 |
| 2. highest version still v3, same sha256 | PASS: `a7cac9e3a1bd...` before and after |
| 3. the next read (S1) uses v3 and passes its edge condition | PASS |
| 4. the temporary file is left behind and not read as memory | PASS: `.tmp-B-86221-2e485816` (1,130,497 bytes) is still in the copy; S1 ignores it |
| 5. the killed watcher has no committed exit file | PASS: no `exit-B.json` |

My prediction held: all five conditions passed. Full output: `runs/20261205T231947Z-premortem/premortem-result.md`. The real `memory/` was not touched.

What this does not show: a power cut (section 3), and what happens to the leftover temporary file over many crashes. Nothing deletes it; it only takes disk space.

## 5. What the trigger did not test

Added 2026-12-06, after the trigger. Sections 1 to 3 are unchanged.

* Only one watcher was killed, on a copy of memory, with no second watcher running. The case where one watcher is killed while the other is recovering from a stale write was not triggered.
* The path where a watcher's second write also fails, and it saves its changes as `pending-<watcher>.json`, was not triggered, live or in a test.
* Claude Code offered the three failure options and wrote the five conditions from the plan. The choice of failure and the prediction are mine.
