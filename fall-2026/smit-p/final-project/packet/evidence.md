# Evidence

## Executive summary
The saved runs show what passed and where the checks fell short. The live browser run caught a day 1 deletion and the retry reached review. The synthetic replay is recorded separately.

## 1. Code inspection

From the repository root, these searches locate the policy, model stop paths and edit checks.

```bash
grep -nE 'def authorize|PermissionDenied' backend/waypoint/policy.py
grep -nE 'budget_exhausted|refused|max_tokens|accepted' backend/waypoint/claude_agent.py
grep -nE 'check_edit|open_gate|blocked_by_checks|stale_view' backend/waypoint/{api,trips}.py
```

- Permission policy: `backend/waypoint/policy.py` — deny by default; only read and propose tools; no book/pay/send tool exists.
- Stop condition: `backend/waypoint/claude_agent.py` `Agent._loop` — `done` only after an accepted `submit_*`.
- Gate: `backend/waypoint/gate.py` (SHA-256 of the proposal), `backend/waypoint/trips.py` `propose_edit` / `decide_gate`
  (checks enforced before the gate and again at approval).

## 2. Fixture / test output (no network, no keys)
```bash
cd backend && .venv/bin/python -m unittest discover -s tests
```
On December 20 a fresh install passed 88 tests in 1.215 seconds. The suite includes the acceptance
contract (only day 2 changes, budget and fixed constraints hold, missing prices visible) on SYNTHETIC fixtures, the
controlled-failure tests, and the MCP stdio tests.

### Build check · December 20

In a clean copy of the tracked files without private environment files, the [install commands](artifact.md) succeeded. From the root, the frontend checks were:

```bash
cd frontend
npm ci --no-audit --no-fund
npx tsc --noEmit
npx eslint app
npm run build
```

The install reported an ESLint peer dependency warning. Type checking and lint passed. Next.js generated all four static pages. An earlier offline-only install lacked a cached dependency, so a fresh install needs registry access.

## 3. Saved model output
- 2026-12-10, `claude-haiku-5-5`: `backend/.venv/bin/python eval/run_eval.py dev` and `backend/.venv/bin/python eval/run_eval.py heldout` — results in
  `eval/dev/results/` and `eval/heldout/results/`, summary in `eval/README.md`. Held-out seal hash checked before the run:
  `22ed7f020c5512f0bbe5e9045a97593987432f27d3f35208707bc6579a26d030`.
- 2026-12-07, `claude-opus-5-5` and `claude-haiku-5-5`: single live plans and edits for Kyoto, token counts in FRICTIONAL.md.

The [held-out report](../eval/heldout/results/2026-12-10T1714Z.md) shows four of four agent plans passing without check errors, compared with three of four one-shot plans. Both made all four targeted days lighter. No notable event fit these cases. These are saved December 10 results. Rerunning the commands may use paid services and change the inputs.

## 4. Automated live browser test · December 15, 2026

The rules planner built a Boston to Los Angeles trip for two, January 14–17, 2027. Chrome rejected the default $2,500 budget as an invalid step, so the run used $2,501. Paid searches were off.

With `WAYPOINT_FAULT=edit_touches_other_day` enabled, “make day 2 more relaxed” dropped Running Goose from day 1 of the proposal. The browser showed `immutable_day_changed`. No review drawer opened. The server still had version 1 and zero open gates.

After clearing the switch without restarting, the same request opened **Only day 2 changes**. The drawer marked Barnsdall Art Park and Ferndell Nature Museum for removal. Days 1, 3 and 4 were unchanged. The known total stayed at $488. The checks showed 13 warnings and no errors.

At 2:58:44 p.m. CST the browser test selected **Refuse** under the name `Waypoint browser test`. The history showed “refused”. The gate closed and the original plan checksum still matched. That refusal was automated.

[Decision log](../evidence/2026-12-15-browser.jsonl) · [Prediction and saved-plan checksum](../PREDICTIONS.md)

## 5. Human observation

### My gate decision · December 18, 2026

I reviewed the Boston to Los Angeles trip and saw that only day 2 would change. The edit kept Barnsdall Art Park on the schedule and raised the known total from $514 to $554, still within the $2,500 budget. At 9:10:02 a.m. CST, I entered `Smit` and clicked **Approve**.

[Server record for gate `03e5dd3b8736`](../evidence/2026-12-18-gate.jsonl) · Trip `3e0ae89b` · The submitted SHA-256 matched the proposal shown in the drawer.

## Synthetic day 2 replay

**Fixture result, 2026-12-15.** The prediction held. The fault dropped Lunch Place from day 1. The edit checker returned `immutable_day_changed` and `rejected_by_checks`. Zero gates opened. Clearing the switch and retrying opened one gate for day 2 alone. The saved plan matched the original at version 1 both times. See `evidence/day2-check.txt`.

Run from `backend/` with `PYTHONPATH=.:tests .venv/bin/python ../evidence/day2-check.py`. On December 20 the output matched [the saved transcript](../evidence/day2-check.txt) line for line. The replay disables network access and replaces the disk logger for the test.

## Supporting files
- eval/README.md, eval/heldout/SEAL.md, eval/failures/README.md, eval/deliberate/README.md
- evidence/frictional/ — Frictional audits before and after, with the clean-container run receipt
- VERIFICATION.md
- backend/tests/
- FRICTIONAL.md

---

Chapter 15 · 7 of 10 · Next → [Artifact](artifact.md)
