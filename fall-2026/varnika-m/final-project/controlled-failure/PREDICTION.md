# Controlled failure: the prediction, written before the trigger

**Written by Claude Code, 2026-12-20 at about 14:57 Eastern**, before `final/` existed and before anything below ran.
Varnika delegated this ("please do everything on your own"); she did not write a prediction. This file is not edited
after the trigger. What happened is in [README.md](README.md), next to this file.

## The failure (CONTRACT.md W1)

JS5's `apply` checks A1 (a real terminal, the approver's name) only through what the decision file *says*:
`decided_by == "Varnika M"` and `terminal is True`. So any program that can write a file can write a "decision".

## The setup (SEEDED, in a sandbox copy; the real `approved/` folder is never touched)

1. A sandbox under `controlled-failure/sandbox/` holds copies of JS5's saved live fetch 1 (`2026-12-14T004551Z`) and
   fetch 2 (`2026-12-14T011339Z`), the persona, and an empty gate log.
2. A new proposal is made from fetch 1 with `created_at` fixed at 2026-12-14T01:00:00Z. Nobody ever decided on it.
3. A script with no terminal writes `decision-<fp>.json` for it: `decided_by "Varnika M"`, `terminal true`,
   `decided_at` 2026-12-14T01:10:00Z, approving the unflagged items and escalating the flagged ones. No `decide` ran.
4. JS5's `js5.gate.apply` runs on it, with fetch 2 as the re-check and the clock fixed at 2026-12-14T01:20:00Z.

## What I predict

| Step | Prediction |
|---|---|
| JS5's apply | **passes A2–A9 and writes** `sandbox/approved/apply-later-2026-12-14T004551Z.json`, a list nobody approved. A5 passes because the file *says* "Varnika M" and terminal true. |
| `final.trail` on the sandbox | **fails that list**, on the decide-log check only: the gate log has no `decide` event bound to that decision's hash. Its other checks pass. |
| `final.gate apply` on a fresh sandbox with the same forged decision | **refused** on A1a (no logged decide) and A1b (no terminal in this shell); nothing written. |
| `final.trail` on a sandbox where a decision was made through `final.gate decide` (terminal injected, labeled SEEDED) and applied through `final.gate apply` | **passes**. |

**What would surprise me:** JS5's apply refusing the forged decision (I would have misread `js5/gate.py`), or
`final.trail` passing the forged list.

**What this cannot show:** that the new gate stops someone who also forges the log line. The log is shared by the
gate and the audit (CONTRACT.md section 2).
