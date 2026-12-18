# SIMULATED: controlled-failure fallback and recovery (not a live result)

**Everything in this folder is SIMULATED.** The real trigger (`runs/2026-12-18-controlled-failure/apply-live.txt`,
Nishant U, 2026-12-18 04:46:21Z) was approved: both postings were live. Nothing here is evidence that any
posting closed. It shows what the agent does when one has.

Made by Claude Code on 2026-12-18 in the git-ignored snapshot `runs/scratch-cf-fallback/` (taken 04:43:15Z,
before the real apply). The real `approved/`, `memory/` and `notes/` were not touched. No request was sent.
The posting that plays "closed", `greenhouse:instacart:7793089`, was chosen by Nishant U.

| File | What |
|---|---|
| `recheck-replay/` | `python -m agent5.replay_fallback --budget 2 --gone greenhouse:instacart:7793089`: manifest (faire 8618124002 served from the saved list as a per-job 200, instacart 7793089 answered 404) and its LABEL.md |
| `apply-SIMULATED.txt` | `python -m agent5 --root runs/scratch-cf-fallback apply --decision d-2026-12-17-01 --recheck-replay …`: **refused**, `recheck_gone`, exit 1 |
| `outcomes-SIMULATED-last-line.jsonl` | the line that apply appended to the **snapshot's** `approved/outcomes.jsonl` (the real file has no such line) |
| `fresh-check/sim_fresh_check.py` | the SIMULATED fresh check: a replay of the saved 2026-12-12 r7 bodies with instacart 7793089 removed from the Instacart list and its per-job check answered 404, run through `agent5.run.run` (PAUSE check, then the JS4 run) on the snapshot root |
| `fresh-check/manifest.json` | its replay manifest; body paths are relative to the snapshot's `replay-fresh-check-SIMULATED/` folder |
| `fresh-check/fresh-check-SIMULATED.txt` | its output: run `2026-12-18-r8-SIMULATED`, 4 replayed requests, exit `incomplete` with "deferred checks: 57 unchecked" (the same exit reason as the real r7), memory 8 → 10 |
| `fresh-check/r8-SIMULATED-report.md` | that run's report |
| `fresh-check/propose-SIMULATED.txt`, `fresh-check/2026-12-18-r8-SIMULATED-44ede6c26069.json` | the proposal from it: 15 entries, instacart 7793089 not among them |
| `recovery/d-2026-12-18-01-SIMULATED.json` | **SIMULATED recovery decision**, copied unchanged from the snapshot: Nishant U approved on the review page (snapshot root, `--budget 1`) the batch `greenhouse:faire:8618124002`, fingerprint `f6dbd340…`, at 2026-12-18T04:57:43Z. It is an approval inside the simulation, not a real shortlist decision |
| `recovery/recheck-replay/` | `python -m agent5.replay_fallback --budget 1 --nothing-gone` (added test-first, commits `6a898771`, `3d267dd0`): faire 8618124002 answered unchanged as a per-job 200. Its LABEL says "fetched 2026-12-18T04:50:44": that is when the SIMULATED replay run saved the body; the content is the 2026-12-12 Faire list |
| `recovery/apply-recovery-SIMULATED.txt` | `python -m agent5 --root runs/scratch-cf-fallback apply --decision d-2026-12-18-01-SIMULATED --recheck-replay …`: **approved**, exit 0, at 04:59:51Z |
| `recovery/outcomes-recovery-SIMULATED-last-line.jsonl` | the line that apply appended to the **snapshot's** `approved/outcomes.jsonl`: 1 replayed check, `same`, `ok: true` |
| `recovery/d-2026-12-18-01-SIMULATED.md` | the shortlist that apply wrote **in the snapshot**, copied unchanged. **SIMULATED:** its text comes from the agent's template and does not itself say SIMULATED; it is not a real shortlist (the real one is `approved/d-2026-12-17-01.md`) |

Not committed: `02-greenhouse-instacart-SIMULATED.body` (1.1 MB), the saved r7 Instacart list with job
7793089 removed. `sim_fresh_check.py` regenerates it from `runs/2026-12-12-r7-live/W-GH/raw/02-greenhouse-instacart.body`.
sha256 of the regenerated body: `094677151ed6b86fb59f1a68c39d6cf78ed3d52701121e95e7733afb3b5ddda0`.

Caveat: a replay run stamps `last_seen` with the time of the replay (2026-12-18T04:50:44Z), although the
bodies are from 2026-12-12. So in the snapshot's memory, a "last seen today" means "present in the
Dec 12 body".
