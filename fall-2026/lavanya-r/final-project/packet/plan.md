# Plan

> Drafted by Claude on 2026-12-20 from Lavanya R's rules ([loop and gate rules](../notes/2026-12-15-loop-and-gate-rules.md),
> [verdict rules](../notes/2026-12-14-rules-draft4.md)) and the code as it ran on 2026-12-20. Checked by Lavanya R on 2026-12-20.

## One README run

| # | Step | Who | Depends on | Evidence it leaves | Stop or refusal path |
|---|---|---|---|---|---|
| 1 | List the setup steps | Claude (`checker/extraction.py`, prompt `checker/prompts/extract.txt`) | the README | `claude/01-extract.json` (prompt and raw reply) | Reply checked by code: every step must sit on the README line it cites. Invalid twice → **stop before the gate**, nothing runs ([rule 3](../notes/2026-12-15-loop-and-gate-rules.md)). |
| 2 | Preflight each step | code (`checker/verdicts.py` `preflight`) | step 1 | verdict shown on the gate screen | No command → unclear; sudo/su/GUI/cloud/docker/systemctl → blocked; literal `<placeholder>` → fail. None of these run. |
| 3 | Gate | a person ([gates](gates.md)) | steps 1–2 | `gate.md`, `gate.json`, `approval.json`, terminal transcript | Refuse → nothing runs. Defer → nothing runs until decided. Changed README/commands/image/permissions/limits → approval invalid. |
| 4 | Run the step | code, in a throwaway container (`checker/sandbox.py`) | step 3; the previous step unless marked independent | `receipts/step-NN.json` (command, line, exit code, output, time) | Budget: 20 steps, 40 Claude calls, 10 minutes; container error → stop, the rest "not run". |
| 5 | Judge a failed step | Claude (`checker/judge.py`, prompt `checker/prompts/judge.txt`) | step 4 failed | `claude/NN-judge.json`; the file list in the receipt | Broken reply → one retry with the error; broken twice → blocked, failure recorded. |
| 6 | Decide the verdict | code (`checker/verdicts.py` `decide`) | steps 4–5 | verdict, reason and evidence in the receipt | Network signal → Claude's fail overridden to blocked. Quote not in output, or cited file not in the list → blocked ("citation failed"). |
| 7 | Record | code (`checker/report.py`, `checker/loop.py`) | step 6 | `trace.jsonl`, `report.md` | After fail/blocked, dependent steps are "not run" with the step that stopped them; if none can run → stop. |

Stops are decided by code only (budgets, container unusable, nothing left that can run, all done). Claude is never asked whether the run is finished.

## The evaluation

| # | Step | Depends on | Evidence |
|---|---|---|---|
| E1 | Lavanya R writes the fixture table and answer key | rules | [fixture plan](../notes/2026-12-15-fixture-plan-v1.md), [decisions](../notes/2026-12-19-answer-key-decisions.md) |
| E2 | Build the fixtures; check each by hand-run with host Python | E1 | [review sheet](../eval/fixture-review-sheet.md) |
| E3 | Lock the key and seal the held-out set **before any tuning** | E2 | commit `f272798e`, [SEAL](../eval/SEAL-heldout.txt) |
| E4 | Dev and failure runs; tune on dev only, each change logged | E3, gate | [tuning 1](../evidence/tuning/2026-12-19-extract-prompt-prerequisites.md), [tuning 2](../evidence/tuning/2026-12-19-judge-file-list-and-signals.md) |
| E5 | Controlled failure: trigger, catch, recover with review | E4 | [controlled failure](../evidence/controlled-failure/README.md) |
| E6 | Freeze tuning; held-out once; baseline; score | E5, gate | [results](../eval/RESULTS.md), [freeze](../notes/2026-12-20-path-rule-freeze-audit-predictions.md) |

**Replanning triggers that happened:** the first dev gate was refused (prerequisite lines listed as steps) → tuning 1, new gate; the first approved dev run missed d04 and d05 and showed the network check's gap → recovery and tuning 2, new gate. **Seal check** (`python3 -m checker.seal check`) reported the held-out set unchanged before and after each change.
