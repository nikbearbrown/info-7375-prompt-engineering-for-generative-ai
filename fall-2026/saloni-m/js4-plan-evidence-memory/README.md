# Job-Search Agent 4 — The Plan, the Evidence, and the Memory

Saloni M · INFO 7375 · Fall 2026 · built and run 2026-12-09 (all times UTC). Due 2026-12-01; late.

**Started from:** my own Job-Search Agent 3 (`../js3-filter-tool-score/`): `js4/policy.py`,
`js4/fetch.py`, `js4/text.py`, `js4/filter.py` and `FILTER.md` (v1.0) are copied from it; the
board parsers in `js4/boards.py` come from `js3/collect.py`; the `claude -p` pattern from
`js3/claude.py`. Day 1 is built from the raw responses JS3 saved on 2026-11-26. Fictional persona
Priya Nair (JS1). No Reallocation Engine or Lectern code was used.

> **Status:** everything a program or Claude can do has run. Saloni still has to confirm the
> review criticisms (PLAN.md §8, last column), decide which checks count as independent
> (EVIDENCE.md §1), write FRICTIONAL.md Part A, and sign or withhold SIGNOFF.md.

| Read this | For |
|---|---|
| [PLAN.md](PLAN.md) | the gate: steps, DAG, edge evidence, stop paths, budgets, the review, and every change after it |
| [EVIDENCE.md](EVIDENCE.md) | the tool evidence matrix, the checks that ran, the planted errors, a check that was wrong |
| [MEMORY.md](MEMORY.md) | versions, the stale write rejected, the two-day diff, fresh-is-not-true, provenance |
| [PREMORTEM.md](PREMORTEM.md) | two watchers and their independence, the premortem and its triggers, injection as data |
| [SIGNOFF.md](SIGNOFF.md) | sign-off (withheld until Saloni signs) and driver's seat |
| [SOURCES.md](SOURCES.md) · [FRICTIONAL.md](FRICTIONAL.md) | what came from where · honest log |

## Language and toolchain

- **Python 3.13.5**, standard library only. No `pip install`, no API key.
- **Claude Code CLI 2.0.20** (`claude -p`, model `claude-sonnet-5-5`; override with `CLAUDE_MODEL`)
  for the plan review, the claims reader, the run summary and the injection test. The filter,
  memory, checks and trace check never call a model.
- macOS (Darwin 25.5), zsh. Built with Claude Code (desktop app, Claude Opus 5.5).

## Exact commands

```sh
cd info-7375-prompt-engineering-for-generative-ai/fall-2026/saloni-m/js4-plan-evidence-memory

python3 -m unittest discover -s tests -t . -v       # 39 tests, offline, < 1 s
python3 -m js4.plan_check                           # is PLAN.md's plan executable? (5 checks)
python3 -m js4.plan_check --mermaid                 # the graph in PLAN.md §3, generated

# runs (each: two watchers at once, then report + trace check) -> out/runs/<UTC>-<label>/
python3 -m js4.run --label day1-seeded --seeded ../js3-filter-tool-score/out/snapshots/20261126T162725Z
python3 -m js4.run --label day2-live --claims 5 --summary         # live GETs + 11 Claude calls
python3 -m js4.run --label premortem-fetch-fail --fail W2         # SIMULATED failure
python3 -m js4.run --label premortem-truncated-W2 --truncate W2   # SIMULATED truncated list
python3 -m js4.run --label premortem-truncated-W1 --truncate W1

python3 -m js4.trace_check out/runs/<run>                         # numbers vs trace
python3 scripts/recheck_claims.py out/runs/<run>                  # re-verify saved replies (C9-C11)
python3 scripts/plant_error.py out/runs/<run>                     # PLANTED errors, caught?
python3 scripts/counterfactual_v01.py out/runs/<run> W2           # what PLAN v0.1 would have written
python3 scripts/injection_demo.py                                 # SEEDED injection, 1 Claude call
```

Re-running changes `out/state/` (new versions). The committed state is v10.

## What ran (2026-12-09 UTC)

| when | what | result | evidence |
|---|---|---|---|
| 02:59 | PLAN.md v0.1 committed before any code | — | `da091f76` |
| 03:01 | plan review attempt 1 | failed: CLI login expired | `review/attempt1-failed-auth-*.json` |
| 03:18:42 | plan review by Claude | 8 criticisms; PLAN v0.2 | `review/claude-review-plan-v0.1.json`, PLAN §8–9, `0e9ea4be` |
| 03:23:08 | day 1, **seeded** from JS3's 2026-11-26 responses | 1,651 postings remembered; memory v0 → v2 | `out/runs/20261209T032308Z-day1-seeded/` |
| 03:23:17 | day 2, live, 10 Claude reads + 1 summary | 1,704 postings; W1 kept 31, W2 kept 52; 245 added, 192 gone; **1 stale write rejected**; 2 remembered-live postings 404; trace check 29/29, Claude summary 20/20 | `out/runs/20261209T032317Z-day2-live/` |
| after day 2 | later findings C9–C11; saved replies re-checked offline | 26/4/6 → 37/0/3 (supported/contradicted/insufficient) | `verified-recheck.jsonl`, PLAN §9 |
| after day 2 | planted errors | both caught | `out/planted/` |
| 03:26:20–03:26:49 | three premortem triggers (simulated) | 0 marked gone each time; v0.1 would have marked 1,534 | `out/runs/*premortem*`, `out/premortem/` |
| 03:27:25 | injection test, SEEDED posting, 1 Claude call | flagged, escaped, refused, memory unchanged | `out/injection/` |
