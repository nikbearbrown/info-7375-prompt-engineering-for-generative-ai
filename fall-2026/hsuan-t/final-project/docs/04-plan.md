# 04 · Plan

Packet document 4 of 10 ([index](README.md)). Drafted by Claude on 2026-12-20. Two plans are here:
how one run works (the system), and how the project was built (the build). Each edge names the
evidence that it holds.

## One run: steps, dependencies, stop and refusal paths

```mermaid
flowchart TD
  P{state/PAUSE?} -->|yes| X0[exit paused]
  P -->|no| O[observe: fetch 3 boards]
  O -->|board fails| BF[board marked failed]
  O --> N[new postings only: state/seen.json]
  N --> PF[prefilter, code: title step 1, location step 2]
  PF -->|fails| SK1[skip, no Claude call]
  PF --> B{Claude budget left?}
  B -->|no| Q[queue: state/queue.json] --> X1[exit budget-exhausted]
  B -->|yes| E[extract, Claude: JSON with quotes]
  E -->|bad shape| NI[needs_isaac]
  E --> QC[quote check, code]
  QC -->|quote not in text| NI
  QC --> D[decide, code: steps 1-6]
  D --> SK2[skip + reason]
  D --> AP[apply card]
  NI --> L[morning list, max 20 cards + fingerprint]
  AP --> L
  L --> G{human gate: Isaac}
  G -->|approve| OK[approved.md, marked seen; Isaac applies by hand]
  G -->|refuse / defer| W[nothing written as approved]
  G -->|unreadable| ESC[escalate]
  classDef stop fill:#f6d5d5,color:#1a1a1a,stroke:#a33
  classDef human fill:#d8e8f6,color:#1a1a1a,stroke:#36a
  class X0,X1,ESC stop
  class G,OK human
```

| Edge | Depends on | Evidence that the edge holds |
|---|---|---|
| pause → stop | `state/PAUSE` exists | `tests/test_pause.py` |
| observe → new postings | board adapters, `state/seen.json` | `tests/test_reused_modules.py` (adapters on saved real samples); `runs/SEEDED-e2e` |
| prefilter → skip without Claude | `agent/decide.py` `prefilter`, profile `target_roles` | `tests/test_contract_decide.py`, `tests/test_titles_and_roles.py` |
| budget → queue → `budget-exhausted` | `agent/budget.py` limits 3 / 10 / 40 / 600 s | `tests/test_contract_policy_loop.py` (queue test, constants test) |
| extract → `needs_isaac` on bad shape | `agent/extraction.py` | `tests/test_extract_and_baseline.py` |
| quote check → `needs_isaac` | `agent/quote_check.py` | `tests/test_contract_quote_check.py`; planted failure `failure/evidence/01-planted.txt` |
| decide → apply / skip | GATE §4 rules | `tests/test_contract_decide.py`; evaluation `runs/eval-*` |
| list → gate | fingerprint over shown cards | `tests/test_contract_gate.py` |
| gate outcomes | Isaac at the terminal | `tests/test_loop_and_gate_cli.py`; `runs/SEEDED-e2e/.../approval.json` (defer, nobody present) |
| model "done" ≠ stop | code decides the exit | `tests/test_contract_policy_loop.py::test_a_model_that_says_it_is_done_does_not_end_the_run` |

**Refusal paths:** any action other than the five allowed is refused
([03-action-surface-map.md](03-action-surface-map.md)); a host off the allow-list is refused;
overwriting a run record without a `y` is refused; a stale, future-dated, changed or
non-Isaac approval is refused ([05-gates.md](05-gates.md)).

## The build: order and evidence (git)

| # | Step | Depends on | Evidence |
|---|---|---|---|
| 1 | Labelling rule (Isaac's D9 steps) | Isaac's decisions | `578e7c7`, later fixes D19 `00372b8`, D21 `26aa111`, D22 `3f09c43`, D23 `ef21aec`, D25 `885b4ac`, D26 `f692eb0` |
| 2 | Gate contract + tests, before new code (R36) | 1 | `f174f8a` precedes `0dd086f` (first implementation) |
| 3 | Extract, quote check, decide, baseline | 2 | `0dd086f`, smoke call `866b575` |
| 4 | Loop, state, list, gate | 3 | `608894a`, SEEDED end-to-end `fd305dc` |
| 5 | Hand labels, 60 postings | 1 | batch 1 `8539379`, batch 2 `c049ff3` |
| 6 | Dev / held-out split before tuning (R29) | 5 | `e7e0a95` |
| 7 | Evaluation: dev runs, one dev-driven fix, held-out once | 3, 4, 6 | `b8a0114`, `ca74168`, `f20a182`, `6c70a98`; [EVAL_REPORT.md](../EVAL_REPORT.md) |
| 8 | Controlled failure: predict, trigger, recover | 3 | `a30929e` → `3a2cd04` → `798104f` → `aeb5f4d` |
| 9 | Packet, pause switch, audit | 7, 8 | this folder's `docs/`, `audit/` |
| 10 | Stranger run, demo, submission | 9 | demo recorded and gate answered by Isaac (`runs/SEEDED-demo-recorded/`); stranger run not done ([STRANGER-RUN.md](../STRANGER-RUN.md)) |

**Stop rule for the build:** no rule changes after the held-out run (`6c70a98`). A change after it
must keep the original held-out numbers and label any new held-out run "after seeing held-out".
