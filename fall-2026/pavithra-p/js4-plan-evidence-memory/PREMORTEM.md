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

To be filled in after the trigger, with the date, the output and the commit.
