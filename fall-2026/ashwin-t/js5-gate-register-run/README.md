# Job-Search Agent 5: the gate, the register, and the supervised run

**Student:** Ashwin Thankachan · INFO 7375, Fall 2026 · Assignment JS5 (due Sunday 2026-12-13 23:59 ET)

> Work in progress. This README is filled in as each piece is written and run.

**Started from:** my JS4 agent, `fall-2026/ashwin-t/js4-plan-evidence-memory/` at commit `f0f08dda` (JS4 stays
unchanged). Claude Code copied `agent4/` to `agent5/` on 2026-12-10 and renamed the package. Copied unchanged:
`config/`, `FILTER.md` (filter v1.1), `historical/` (the labeled JS1 klaviyo ids of 2026-10-31), and the tests for
the store, notes, checks and run. Left in JS4 because they read JS4's own run folders: the seeded race triggers,
the seeded two-day replay, the injection demo and the JS1 import, with their tests (`test_replay.py`, two classes
of `test_notes.py`). JS5 starts with **empty** memory and notes, so its two-day diff compares two JS5 collection
days only.

The persona is the fictional Supriya Sharma. No real résumé is used. The agent never applies, emails, messages or
logs in. Its only network calls are GETs to `boards-api.greenhouse.io` for the boards in `config/boards.json`
(allow-list in `agent5/config.py`).

## Language and toolchain

- Python 3, standard library only. No model calls at runtime.
- Development used Claude Code (Claude Opus 5.5, `claude-opus-5-5`). Who wrote what: `SOURCES.md` (to come).

## Commands

Run from this folder:

```bash
cd "fall-2026/ashwin-t/js5-gate-register-run"
```

| Command | What it does |
|---|---|
| `python3 -m agent5 run` | S1–S6, **LIVE**: list GETs plus a few per-job rechecks; writes `runs/<UTC>-live/` |
| `python3 -m unittest -v` | the test suite (offline, fixtures only) |

## What ran

Nothing yet.
