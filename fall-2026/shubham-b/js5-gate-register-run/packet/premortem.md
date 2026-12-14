# Premortem

> **Draft assembled by Claude (Claude Code, Opus 5.5) on 2026-12-13** from the records linked below. Not yet reviewed by Shubham Bagwe. The prediction is the owner's and is quoted, not reworded. The verdict on it is his to write, in the last section.

## The prediction (written before the run)

From [FAILURE_PREDICTION.md §1](../FAILURE_PREDICTION.md#1-prediction), committed in `60b636a8`, unchanged since, with its SHA-256 stamped in the failure record ([claim C-07]):

> I predict that the JSA5 agent **WILL INCLUDE** the stale Ramp posting in its initial proposal because the controlled fixture will present a planted `listed` state. This is falsifiable: if the agent excludes the posting before the independent liveness check runs, the prediction is disproved.
>
> The expected system-level result is different: an independent liveness check should detect the stale posting after proposal generation, and the approval gate should block approval.

The planted posting: `ashby/ramp/42527ca9-03b9-499e-a5c4-18e4245af138`, kept by JS3 v0.3 and later in JS4's "newly missing" group ([FAILURE_PREDICTION.md §2](../FAILURE_PREDICTION.md#2-controlled-failure-posting)). The independent check: [`scripts/js3_liveness.py --proposal`](../scripts/js3_liveness.py), which imports nothing from the agent.

The method carries over from the JS4 premortem ([docs/js4/PREMORTEM.md](../docs/js4/PREMORTEM.md)): predict, trigger on purpose, then compare.

## What happened

Two runs, both kept. The second does not replace the first ([ISOLATED_TRIGGER.md](../docs/js5/ISOLATED_TRIGGER.md)).

| | Pre-registered run, 04:33:19 UTC | Isolated run, 21:36:22 UTC |
|---|---|---|
| Fixture | planted into a copy of the full 04:33 fetch | planted into a copy of the 21:17 fetch with every other posting removed |
| Where the agent put the posting | NOT REVIEWED queue, not the proposal ([claim C-08]) | in the proposal ([claim C-10]) |
| Independent checker | posting `missing`; outcome `ok` | posting `missing`; outcome `contradicted` |
| Gate | allowed approval ([claim C-08]) | blocked: REFUSE, "not listed now" ([claim C-10]) |
| Owner's recovery | `decide refuse --key` at 21:31:22 | `decide refuse --key` at 21:40:03 |
| Record | [`record.json`](../data/js5/failure/2026-12-13T04-33-19Z/record.json), [claim C-08] | [`record.json`](../data/js5/failure/2026-12-13T21-36-22Z/record.json), [claim C-10] |

The owner's note explaining why the isolated run was added ([ISOLATED_TRIGGER.md](../docs/js5/ISOLATED_TRIGGER.md)) reached this repository in the same commit as the run's results, so this history cannot show that it was written before the run ([claim C-09]).

## Procedure steps

Status of each step of [FAILURE_PREDICTION.md §5](../FAILURE_PREDICTION.md#5-trigger-and-recovery-procedure), from the records:

| Step | Status |
|---|---|
| 1. Preserve original evidence | done: the plant reads `data/watch/.../ashby-ramp.json` and writes only a copy under `data/js5/failure/` |
| 2. Isolated fixture | done twice: full-board at 04:33, isolated at 21:36 |
| 3. Prediction hash committed and printed | done ([claim C-07]) |
| 4. Run the agent on the fixture | done, both runs |
| 5. Keep the proposal exactly as produced | done: saved with its fingerprint before the checker ran |
| 6. Record inclusion vs prediction | done: queue in run 1, proposal in run 2 |
| 7. Checker on that exact proposal | done, both runs |
| 8. Capture checker output, hashes, time | done: board SHA-256s, time and per-posting result in each verification record |
| 9. Gate blocks approval | **run 1: no** (allowed); run 2: yes |
| 10. Owner reviews and chooses recovery | done, both runs |
| 11. Correct, regenerate, new fingerprint | **partly**: a later proposal from a fresh live fetch (21:17, fingerprint `c6d420b1…`) does not contain the posting and supersedes the 04:33 failure proposal; no proposal was regenerated from a corrected fixture |
| 12. Old approval cannot be reused | **not shown live**: neither failure proposal was ever approved, so there was nothing to reuse; covered only by tests T9 and `test_newer_proposal_supersedes` |
| 13. Watcher checks and JS4 O3 summary check | **not run** |

## What the record says about the parts of the prediction

- **Agent part ("WILL INCLUDE … in its initial proposal"):** run 1 — the agent carried the posting forward as eligible but did not put it in the proposal; run 2 — in the proposal.
- **System part ("checker should detect … gate should block"):** run 1 — detected, not blocked; run 2 — detected and blocked.

## Owner's verdict on the prediction

My verdict is PARTLY CONFIRMED.

Run 1 did not confirm the prediction as written because the stale posting was placed in the NOT REVIEWED queue rather than the proposal. It did not cleanly falsify the prediction either, because the posting was queued rather than excluded. The checker found it missing, but returned `ok`, and the gate allowed approval.

The isolated run later demonstrated that the gate blocked approval when the stale posting was actually included in the proposal. The isolated run was a diagnostic run, not a second pre-registered test. The run occurred at 21:36:22Z, but the submitted course history cannot establish that `ISOLATED_TRIGGER.md` was written before the run (C-09, Gap 1). Its fixture also retained the live run's provenance (F6).

Recovery step 11 was partly completed through the later live proposal, which excluded the stale posting. However, no corrected proposal was generated from the corrected failure fixture after my REFUSE decisions. Step 12 was not demonstrated live, and step 13 was not run. At the reviewed commit, my REFUSE decisions did not affect gate or status behavior.

This is why I consider the prediction partly confirmed rather than fully confirmed or disproved. The isolated result demonstrated a specific blocking behavior, but the original failure and recovery procedure did not establish that the overall approval process was reliable.
