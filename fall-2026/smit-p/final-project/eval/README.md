# Eval

Compares three planners on the same trips, scored only by plain-code checks (validator, edit checker, budget),
never by a model's opinion:

- **rules**: Waypoint's deterministic planner (no Claude).
- **agent**: Waypoint's Claude agent loop (tools, checker feedback, retries; `backend/waypoint/claude_agent.py`).
- **baseline**: one Claude call, no tools, no feedback (`backend/waypoint/baseline.py`); same candidate places and day
  windows, asked to give each stop's listed price or null.

Each case also asks for "make day N more relaxed" on the same base plan (the rules plan) and checks that only day N
changed. Model: `claude-haiku-5-5`. Run: `backend/.venv/bin/python eval/run_eval.py dev|heldout`.
Live inputs are saved per case in `eval/*/snapshots/` (gitignored) so reruns use the same data.

## Results (2026-12-10)

| Set, run | System | Plans done | Plans with 0 check errors | Made-up places | Made-up prices | Notable events scheduled / fit | Edit changed only that day | Edit made the day lighter | Claude cost |
|---|---|---|---|---|---|---|---|---|---|
| dev, run 1 (before fixes) | agent | 5/6 | 5 | 0 | 0 | 0/1 | 5/5 | 4/5 | $0.079 |
| dev, run 1 | baseline | 6/6 | **1** | 4 (2 trips) | 2 | 0/1 | 6/6 | 6/6 | $0.080 |
| dev, run 2 (after fixes) | rules | 6/6 | 5 | 0 | 0 | 1/1 | 6/6 | 5/6 | $0 |
| dev, run 2 (after fixes) | agent | 6/6 | 5 | 0 | 0 | 1/1 | 6/6 | 6/6 | $0.053 |
| **held-out, once** | rules | 4/4 | 3 | 0 | 0 | 0/0 | 4/4 | 3/4 | $0 |
| **held-out, once** | agent | 4/4 | **4** | 0 | 0 | 0/0 | 4/4 | 4/4 | $0.038 |
| **held-out, once** | baseline | 4/4 | 3 | 2 (1 trip) | 1 | 0/0 | 4/4 | 4/4 | $0.075 |

Total Claude cost of all runs: about $0.32 (computed from token counts at list prices, not read from a bill).

What the numbers say, and do not say:
- The agent and the rules planner never use a place or a price that is not in the sources; the baseline did on 3 of
  10 trips. In the agent, the same model's mistakes are caught by the checks and sent back; the baseline has no second
  chance. On the held-out set the gap was small (baseline 3/4 clean), so this is not a large-sample claim: 10 trips.
- The one "error" left in the agent's dev run 2 is Boston→Kyoto being over budget: the $2,184 fare plus lodging exceeds
  the $2,500 budget. The plan is accepted with that warning shown, by design (see failure case F9).
- The baseline kept other days unchanged on every edit here, although nothing forces it to. In Waypoint the edit
  checker enforces it.
- Held-out caveat: in Boston→Lisbon all three systems used a **driving** option of 41 km that the routing server
  returned for an ocean crossing (failure F13). The held-out numbers above are from that one run, unchanged. The bug
  was fixed afterwards; a rules-only re-check (`heldout/results/post-fix-check-*`) is not a held-out result.
- The held-out set had no notable events in its dates, so the event rule is tested only on the dev set.

Files: `dev/results/2026-12-10T1700Z.*` (run 1), `dev/results/2026-12-10T1710Z.*` (run 2),
`heldout/results/2026-12-10T1714Z.*` (held-out). Seal: `heldout/SEAL.md`. Failure cases: `failures/README.md`.

## Deliberate failure cases (2026-12-14)
12 inputs built to make Waypoint fail (impossible trips and budgets, edits it cannot do, gate decisions it must refuse, tools that act in the world). 12/12 failed safely on the rules planner, at no cost. Cases were committed before the run. Details and limits: `eval/deliberate/README.md`.
