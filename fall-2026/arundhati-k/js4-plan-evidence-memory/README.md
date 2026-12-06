# Job-Search Agent 4: The Plan, the Evidence, and the Memory

Arundhati K · INFO 7375 · Fall 2026 · persona: Rohan Desai (fictional, `persona/rohan-desai.resume.example.json`)

**Started from** my JS3 agent (`../js3-filter-tool-score/`): same three boards (Stripe and Figma on Greenhouse,
Notion on Ashby), same allow-list, same persona. Saved raw from 2026-11-10 (JS2) and 2026-11-25 (JS3) is copied
into `data/raw/` (see [data/raw/PROVENANCE.md](data/raw/PROVENANCE.md)); runs from those folders are **SEEDED**.

> Status 2026-11-30: PLAN.md and the PREMORTEM prediction were committed at `e399cdc9` **before any run**; the code at
> `e2f746b3`; then all runs below (outputs in `evidence/runs/`, `out/`, `state/`). Earlier status line, kept: **No run in this folder yet** (until 2026-11-30). `run.py` refuses to run until
> PLAN.md has no `[ARUNDHATI]` markers and is committed (gate G-PLAN, `jsagent4/gate.py`); the premortem trigger
> also needs PREMORTEM.md's prediction committed (G-PREMORTEM).

## Where each deliverable is

| brief item | file |
|---|---|
| PLAN with review, counterexample, reopened decisions | [PLAN.md](PLAN.md) §1–8; review: [evidence/review/01-claude-first-review.md](evidence/review/01-claude-first-review.md); my checks: [evidence/review/02-my-checks.md](evidence/review/02-my-checks.md) |
| Plan written before the run | gate commit `e399cdc9` comes before code `e2f746b3` and runs `dc6429bd`; `run.py` refuses to run unless PLAN.md is committed and complete (`jsagent4/gate.py`) |
| Tool evidence matrix + check outputs | [evidence/EVIDENCE-MATRIX.md](evidence/EVIDENCE-MATRIX.md); `out/day-*/checks.json`; planted error: [evidence/runs/04-plant-2026-11-25.txt](evidence/runs/04-plant-2026-11-25.txt) |
| State versions, stale-write rejection, two-day diff | `state/versions/v0–v4.json`; `out/premortem-cas-on/rejections.jsonl`; [evidence/runs/03-diff-2026-11-10-to-2026-11-25.txt](evidence/runs/03-diff-2026-11-10-to-2026-11-25.txt) (seeded), [06](evidence/runs/06-diff-2026-11-25-to-2026-11-30.txt) (live) |
| Fresh is not true | [evidence/runs/07-live-check-2026-11-30.txt](evidence/runs/07-live-check-2026-11-30.txt), `out/live-check-2026-11-30/fresh-not-true.json` |
| Two watchers, one notes file | `jsagent4/watchers.py`, `state/notes.jsonl` (each line: watcher + memory version; posting text under `data`) |
| Premortem, prediction then trigger | [PREMORTEM.md](PREMORTEM.md) (prediction in `e399cdc9`); runs [08](evidence/runs/08-premortem-cas-off-s6-first.txt), [09](evidence/runs/09-premortem-cas-off-live-first.txt), [10](evidence/runs/10-premortem-cas-on.txt) |
| Sign-off and driver's seat | [SIGNOFF.md](SIGNOFF.md) |
| Sources, AI use, honest log | [SOURCES.md](SOURCES.md), [FRICTIONAL.md](FRICTIONAL.md) |
| What the runs showed | [evidence/runs/FINDINGS.md](evidence/runs/FINDINGS.md) |
| Real improvement (before/after) | work-auth claims checked for meaning: 50 → 1,081 of 1,081; agent's "mentions" wrong 40/50 — [11a](evidence/runs/11a-recheck-silent-first-version.txt) → [11b](evidence/runs/11b-recheck-silent-sense-aware.txt), logs 06–09 |

## Dependency graph (drawn by Claude from my PLAN §2)

```mermaid
flowchart LR
  S0[S0 init memory v0] --> S1[S1 collect]
  S1 --> S2[S2 normalise] --> S3[S3 claim] --> S4[S4 check]
  S1 --> S4
  M[(memory: read version)] --> S4
  S4 --> S5[S5 summarise]
  S4 --> S6[S6 memory write, CAS]
  S6 --> S7[S7 two watchers -> notes]
  CL[C-LIVE live-check] -. second writer .-> S6
```

## Language and toolchain
Python 3, standard library only (developed on Python 3.15.0, macOS). Network only in `day` without `--seeded`
and in `live-check`: GET to `boards-api.greenhouse.io` and `api.ashbyhq.com`, allow-listed in `jsagent4/collect.py`.
No Claude calls in the agent itself (`max_claude_calls_per_run: 0`). Claude Code wrote most of the code (see SOURCES.md).

## Layout (plan step → file)
| step | file |
|---|---|
| S1 collect, S2 normalise | `jsagent4/collect.py` |
| S3 claim (the generator) | `jsagent4/claims.py` |
| S4 check (C-QUOTE, C-PAY, C-REMOTE, C-SILENT, C-MENTIONS, C-LIVE, C-SUMMARY) | `jsagent4/checks.py` |
| S5 summary + two-day diff | `jsagent4/report.py` |
| S6 memory (versioned, compare-and-set, sources on every fact) | `jsagent4/memory.py` |
| S7 two watchers, one notes file | `jsagent4/watchers.py` |
| PLAN §3 edge conditions, checked between steps (a failing edge stops the run) | `jsagent4/edges.py` |
| gate (plan + premortem, in code) | `jsagent4/gate.py` |
| budgets | `config/budgets.json` (values = my PLAN §5) |
| evidence matrix | `evidence/EVIDENCE-MATRIX.md` |

## Exact commands (from this folder)

> Re-running writes new timestamps into `state/` and `out/`, over the recorded evidence. To keep the recorded runs as
> submitted, run in a copy of this folder (or `git checkout -- state out` afterwards). Live commands (`day` without
> `--seeded`, `live-check`) make GET requests to the two allow-listed hosts only.
```bash
python3 -m unittest discover -s tests -t .
```
```bash
python3 run.py day --date 2026-11-10 --seeded
```
```bash
python3 run.py day --date 2026-11-25 --seeded
```
```bash
python3 run.py diff 2026-11-10 2026-11-25
```
```bash
python3 run.py day --date 2026-11-30
```
```bash
python3 run.py diff 2026-11-25 2026-11-30
```
```bash
python3 run.py live-check --date 2026-11-30 --sample 20
```
```bash
python3 run.py plant --date 2026-11-25
```
```bash
python3 run.py recheck-silent --date 2026-11-30
```
```bash
python3 run.py premortem --cas off --order s6-first
```
```bash
python3 run.py premortem --cas off --order live-first
```
```bash
python3 run.py premortem --cas on
```

## What ran
- 2026-11-26: `python3 -m unittest` — 35 tests OK ([log](evidence/logs/01-tests.txt)).
- 2026-11-26: code changed to match PLAN §2–3 (memory file created at v0; a failed board no longer stops the run or marks its postings gone; "listed" kept apart from "confirmed live"; notes record watcher + memory version; `edges.py`). `python3 -m unittest` — 49 tests OK ([log](evidence/logs/02-tests-after-plan-s2-s3.txt)). No agent run in this folder yet.
- 2026-11-26: code changed to match my PLAN §4 rules. S6 is now one compare-and-set write against the version read before S4. On a stale write it rejects, re-reads the latest version, reports the conflict and writes nothing. The second writer of `state.json` is C-LIVE (`live-check`). The watchers (S7) only append notes. `collect` rejects bad JSON or postings with a reason and does not retry. Posting text missing → claim is `unknown`. `live-check` reports unchecked postings when the request budget runs out. `python3 -m unittest` — 54 tests OK ([log](evidence/logs/03-tests-after-s6-s7-restructure.txt)). No agent run in this folder yet.
- 2026-11-30: Claude's first review of PLAN.md ([evidence/review/01-claude-first-review.md](evidence/review/01-claude-first-review.md)) found R1 (the diff counted a failed board as 174 removed) and R2 (after a failed run, 155 postings were claimed new). I added a §4 rule (PLAN §7, §8). 9 tests were written first and failed ([log 04](evidence/logs/04-gap-tests-before-code.txt)). Then code: per-board last success/failure kept in memory, `new` = "returning after an unverified gap", `diff` uses the last successful snapshot and marks a failed board incomplete. 63 tests OK ([log 05](evidence/logs/05-tests-after-gap-rule.txt)). No agent run in this folder yet.
- 2026-11-30 02:13–02:15 EST, after the gate commit `e399cdc9` (run by Claude Code at my go-ahead; summary in [evidence/runs/FINDINGS.md](evidence/runs/FINDINGS.md)):
  - 01, 02: seeded 11-10 and 11-25 days, all 7 edges pass, memory v0 → v2
  - 03: diff 11-10 → 11-25 (seeded): 892 kept, +196, −181, 58 changed
  - 04: planted error, summary 251 vs trace 194, caught by C-SUMMARY
  - 05: **live** day 11-30, 3 requests, all boards ok, memory v3
  - 06: diff 11-25 → 11-30: 1068 kept, +13, −20, 4 changed
  - 07: **live** C-LIVE on 20 postings memory listed as live: **11 gone** (fresh is not true), memory v4
  - 08–10: premortem trigger. Compare-and-set off loses one writer's update silently (either one, depending on order); on rejects the stale write.
- 2026-11-30 (after my audit request): gap found — 1,031 'silent' work-auth claims were never checked. C-SILENT was added, tests first (logs 06 → 07). Run 11a showed it shared the generator's 'sponsor' blind spot, so tests first again (08 → 09): a sense-aware C-SILENT plus C-MENTIONS. Run 11b: 1,031 silent pass; **40 of 50 'mentions' claims fail** (business 'sponsor' / card 'Visa'); planted relabels caught exactly the 10 real statements. 78 tests OK ([log 09](evidence/logs/09-tests-after-sense-checks.txt)). Memory not touched.
- 2026-12-01: I opened `stripe:8319488` myself ("builds executive sponsorship" = business sense) and read the diff of `a8a1133f`; my decision: accept with limitations. Two known misses pinned as tests (`KnownMisses`), 80 tests OK ([log 10](evidence/logs/10-tests-known-misses.txt)); see FINDINGS.md.
