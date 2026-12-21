# DayThread application and dashboard architecture

Status: plan written 2026-12-17 by Claude (Opus 5.5) from Aditya's dashboard requirements, approved
by Aditya 2026-12-18 ("I approve the proposed fine-tuning configuration and dashboard
architecture"), **built 2026-12-18**. Differences from the plan are noted where they occur. The Python interface (`daythread/api.py`, v0.5.1), the
acceptance tests, the gate rules, the evaluation protocol and the pass thresholds are unchanged by
it. The dashboard is a client of that interface: it adds no behaviour of its own.

## Principles

1. **Every control calls the real backend.** Buttons map to `DayThread` methods through the API
   below. The front end computes nothing it then displays as a result.
2. **No fabricated data.** Every number, trace, curve and decision on screen comes from the SQLite
   database or from a saved run file (`runs/…`). A view with no data shows a labelled empty state
   ("No training run recorded yet"), never a placeholder chart.
3. **Simulated means simulated.** Receipts say "local simulated receipt; nothing was sent".
   Automated decisions in tests are labelled simulated. Only Aditya clicks approve, refuse or defer
   in the demo and the controlled-failure review (worksheet A3).
4. **The held-out set is invisible** until the single authorized final evaluation. The server has
   no path to `~/DayThread-sealed/` and no endpoint that reads it. After the final evaluation it
   shows only the committed result files.
5. **Local only.** The server binds to `127.0.0.1`, makes no outbound network calls at runtime, has
   no external delivery and needs no paid service. No authentication: the reviewer name is a typed
   label ([gates §5.3](packet/gates.md)).
6. **Training stays under Aditya's control.** The dashboard displays recorded training runs; it
   has no "train" button.

## Stack and layout

| Layer | Choice | Where |
|---|---|---|
| Core | Python 3.12 standard library + SQLite (`sqlite3`), PyTorch and Transformers for the checker | `daythread/` |
| API | FastAPI + uvicorn (pinned in `requirements.txt`) | `server/` |
| UI | React + TypeScript + Vite, Tailwind CSS, shadcn/ui components (copied into the repo; MIT), Recharts | `web/` |
| Data / models | generated data, saved runs; weights ignored by Git | `data/`, `runs/`, `models/` |

`web/dist/` (the built UI) is committed, so a fresh clone needs **only Python** to run the app.
Node 22 is needed only to change the UI. One startup command, from `final-project/`:

```bash
./start.sh        # creates .venv if missing, installs requirements, serves API + UI on http://127.0.0.1:8765
```

*Course note:* the course contributor guide (`AGENTS.md`) asks for Python-only implementations in
course lessons. Aditya chose a React/TypeScript front end for this project on 2026-12-17; the final
project brief allows any stack. The departure is recorded in the README and in
[docs/validator-conflict.md](docs/validator-conflict.md), not hidden.

## Core modules (implementing `daythread/api.py`)

*As built (2026-12-18):* the planned split was collapsed into five files. `api.py` holds the
`DayThread` methods (H1–H5 and the loop), `store.py` the SQLite schema and event log, `rules.py`
the splitting, routing and suppression rules, `policy.py` the action policy and `checker.py` the
trained-checker loader. The table below is the original plan.

| Module | Handoff / role |
|---|---|
| `store.py` | H1 append-only raw store, SHA-256 per turn, `verify_raw`; append-only `events` table (audit trail) |
| `observations.py` | H2 quote and span verification |
| `rules.py` | deterministic negation, attribution, near-match and tense rules, each with a named reason |
| `checker.py` | `TrainedChecker` (loads `models/daythread-checker`, threshold and revision from `checker.json`) |
| `checks.py` | H3 `run_checks`, unscored-row handling (v0.5), automatic evidence observation |
| `review.py` | H4 proposals, snapshots, snapshot requests, `decide` (v0.5.1 check order), action policy (§4) |
| `executor.py` | H5 separate executor, atomic single-use approval, simulated receipt |
| `loop.py` | bounded `run_session` (§9): record_turn → verify_raw → run_checks, budgets, trace |
| `api.py` | the existing interface, now delegating to the modules above |

## API (all under `/api`; every write goes through `DayThread`)

| Endpoint | Calls | Dashboard view |
|---|---|---|
| `GET /overview` | counts from SQLite: sessions, sentences by final status, review items by status, receipts | 1 Overview |
| `GET /scenarios` | fixture list as built: `three-cases`, `raw-tumble`, `quiet`, `overflow` ([server/scenarios.py](server/scenarios.py)). The planned Peg Day 1 / Day 2 fixtures were not built (R2-03) | 2 Simulator |
| `POST /sessions` | `run_session(client, session, day, turns, budgets)` | 2 Simulator, 4 Agent trace |
| `GET /sessions/{id}` | `get_turns`, `inspect_session`, stored trace | 3 Sentence analysis, 4 Agent trace |
| `GET /review` | `list_proposals` | 5 Review queue |
| `POST /review/{item}/snapshot` | `review_snapshot` (records a snapshot request) | 5 Review queue |
| `POST /review/{item}/decision` | `decide` with the exact `snapshot_request_id` and digest the page rendered | 5 Review queue |
| `POST /proposals/{id}/revise` | `revise_proposal` (policy refusals shown with their code) | 5, 7 |
| `POST /proposals/{id}/execute` | `execute` (separate executor) | 5, 8 |
| `POST /lab/forced-omission` | `summary_only_concerns(damaged summary)` and `run_checks` on the raw record, side by side | 7 Controlled Failure Lab |
| `GET /audit` | `events` table: turn hashes, observations, checks, snapshot requests, decisions, refusals, receipts | 8 Audit trail |
| `GET /evaluation` | reads `runs/eval/dev/*.json`, `runs/eval/challenges/*.json`, and after the final run `eval/results/final/` | 6 Model evaluation |
| `GET /training` | reads `runs/training/<id>/train_log.jsonl`, `epochs.json`, `run.json` | 9 Training view |

## The nine views

1. **Overview**: live counts and status badges (checker loaded or missing, last run, items
   awaiting review). It shows a banner when the checker is missing, because run_checks is then
   `incomplete`.
2. **Check-in simulator**: compose a fictional conversation (speaker + text rows) or load a
   predefined scenario. It runs the real loop with chosen budgets (capped at 20 turns and 40 tool
   calls).
3. **Sentence analysis**: each client sentence with its exact span highlighted. Columns: model
   score, threshold, model revision, each deterministic rule result with its reason, and final
   status. Unscored rows are shown as `needs_review`. A keyword-hit column shows what the frozen
   baseline would have done.
4. **Agent execution**: H1–H5 as a step diagram, from the real trace: each tool call in order,
   retries, remaining budgets after every step, the stop reason, operational notices.
5. **Review queue**: pending, deferred and decided items. The snapshot panel shows evidence quotes
   with surrounding turns, the proposal payload, the digest, the absolute expiry, and the
   decision history. Approve, refuse and defer send the page's own snapshot request id. Errors
   such as `display_not_fresh` or `snapshot_request_consumed` are shown verbatim.
6. **Model evaluation**: keyword vs untrained vs fine-tuned, from saved prediction files.
   Confusion matrices, precision, recall, F2 and FPR with numerators and denominators, per case
   type, per topic, and the five challenges. N/A where a denominator is zero. The held-out column
   is empty until the final evaluation exists.
7. **Controlled Failure Lab**: the original summary, the summary with "just a little tumble"
   removed, the summary-only result, the raw-transcript result (which sentence and score), and the
   path to a review item that Aditya reviews, including the stale old approval being refused.
8. **Audit trail**: the persisted events in order, with hashes, approvals, refusals, stale
   decisions and simulated receipts. Read-only.
9. **Training and experiments**: loss curves, development F2 per epoch, the selected epoch and
   threshold, data hashes and environment, all read from the recorded run. Empty state before
   Aditya's run.

Accessibility: WCAG AA contrast, keyboard-operable controls, statuses shown by text and icon, never
by colour alone, and a responsive layout down to tablet width.

## Build order and scope control (deadline 2026-12-20 23:59 ET)

| Priority | Work | Done when |
|---|---|---|
| P0 | core modules; Aditya's 19 acceptance tests and Claude's 67 reference tests pass | test runs recorded in VERIFICATION.md |
| P0 | API + views 5 (review), 7 (lab), 6 (evaluation), 3 (analysis) | Aditya can run the controlled failure end to end in the UI |
| P1 | views 2 (simulator), 4 (agent trace), 8 (audit) | each driven by real runs |
| P2 | views 1 (overview), 9 (training), visual polish | real data or labelled empty state |

If time runs short, P2 polish is cut first; correctness, tests and evidence are not. API tests use
FastAPI's test client against a temporary database. The UI is checked with a type-check, a
production build, and screenshots of real runs taken for the evidence file.

## Themes (added 2026-12-18)

The light and dark themes were added at Aditya's request on 2026-12-18. They are built as follows.

- **Tokens:** all colours are semantic CSS variables in `web/src/index.css`, with one block for
  light and one for dark. Tailwind utilities are generated from them through `@theme inline`:
  `bg-card`, `text-muted-foreground`, `bg-success-surface`, `text-danger`, `bg-highlight` and so
  on. Components never name a raw colour.
- **Charts:** charts read `--chart-*` (ink, grid, axis, cursor) and `--series-*`. The series use
  dataviz palette slots 1–3, with light and dark steps validated all-pairs, so charts follow the
  theme without re-rendering.
- **Choosing the theme:** an inline script in `index.html` applies the stored choice, or else the
  OS preference, before first paint. `web/src/lib/theme.tsx` then keeps it in step with
  localStorage, OS changes and other tabs.
- **Switching:** the toggle (`web/src/components/ThemeToggle.tsx`) only flips a class on `<html>`.
  No component remounts, and no API call is made.
- **Checks:** `web/scripts/check_contrast.py` checks every token pair against WCAG AA. The
  browser checks are in [VERIFICATION.md](VERIFICATION.md) V-10.
