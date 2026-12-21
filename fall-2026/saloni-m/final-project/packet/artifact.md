# 8. Artifact

prev: [evidence](evidence.md) · next: [audit note](audit-note.md)

The working system is the `optc/` package in this folder: Python 3.13, standard library only, no API
key. Exact commands, the toolchain and what ran: [README](../README.md).

## Where each agentic part lives

| part | where | proof |
|---|---|---|
| loop: observe → decide → act → record → stop | `optc/loop.py` `run()` | `out/runs/<id>/trace.jsonl`; `TestLoop` |
| exits and budget | the same function: `runway-halt`, `paused`, `budget-requests` (100), `budget-seconds` (300), `errors` (3 in a row), `done`; `config/budgets.json` | `TestLoop` (5 stop tests); `stop_reason` in every `run.json` |
| tools | `optc/tools.py`: `fetch_posting`, `check_page` (v1.2), `list_board`, `lookup_sponsor`, `read_json`, `write_text`; `optc/gate.py`: `export_shortlist` | — |
| permission policy, in code | `optc/policy.py` + `config/policy.json` | `TestPolicy` (7 tests); F10–F12 |
| memory / state | `optc/memory.py` (dated evidence, reused only if ≤ 2 days old); `out/decisions.jsonl` (gate history) | `TestMemory` |
| stop condition that is not "the model said so" | there is no model at run time; every stop is one of the six above | `TestLoop` |
| human gate bound to what was seen | `optc/gate.py` (fingerprint = SHA-256 of the rendered report) | `TestGate` (12 tests); [gates](gates.md) |
| independent check | `optc/check.py` (does not import the rules) | `TestIndependentCheck`; the controlled failure |
| evaluation that can say no | `optc/evaluate.py` + `eval/` | [evidence §2–4](evidence.md) |

## One full worked example (asked for in the film feedback)

Output of `python3 scripts/worked_example.py greenhouse:pathai:8696764002` (offline, v3 snapshot of 2026-12-20). This is a **dev** posting, and one of the two October postings still open. A held-out posting was not used, so the example could not leak the held-out set.

**Posting:** Software Engineer I, Fullstack at pathai (greenhouse:pathai:8696764002), Boston, MA (Hybrid)  
**Checked:** Greenhouse API 200 at 2026-12-20T21:55:12Z; first published 2026-08-11T13:48:58-04:00 [record]  
**Exact words kept** (sentences mentioning sponsorship, citizenship or years): none: the posting does not mention sponsorship  
**Refusal phrase:** none found (not a promise to sponsor)  
**Years asked:** None (persona 1) [record vs your-input]  
**H-1B record:** PATHAI INC: 78 approvals, 97.5%, p = (97.50/100) x min(1, 78/20) = 0.975 → Proven [record]  
**Runway:** min(192 days to OPT end, 90 − 28 − 10 = 52) = **52 days** [your-input]  
**Hiring lag guess:** 45 days (mid band) [your-input] → slack 7 days  
**Decision:** **network first** (weak-or-tight), rules 1.2  

| hiring-lag guess | slack | decision |
|---|---|---|
| 30 days (-15) | 22 | apply (strong-sponsor-room) |
| 45 days (+0) | 7 | network first (weak-or-tight) |
| 60 days (+15) | -8 | skip (timeline) |

FRAGILE: True. The answer depends on a guess, not on a record.

The last line is the main point of the film feedback. The same posting is **apply**, **network first** or **skip** depending on a hiring-time guess I have no data for. So the report labels it FRAGILE rather than presenting one answer.

