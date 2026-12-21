# Final Project — A Job-Search Agent You Can Check

Varnika M · INFO 7375, Fall 2026 · 2026-12-20 · Python 3 (standard library only)

An agent that reads three public job boards, filters about 1,000 postings down to the few that might fit one
**fictional** candidate (Aarav Patel), puts at most 10 in front of a person with the reasons, and writes a posting to a
local "apply later" list **only** after that person approves it at a gate bound to exactly what they saw. It never
applies, emails, messages or logs in.

**Who built what (in one line):** Varnika made the agent's decisions across JS1–JS5 (boards, persona, rules, pass lines,
her gate decisions), while Claude Code wrote most of its code then too; today she chose the scope, and **Claude Code built
today's additions and ran every step of 2026-12-20**, after she said "please do everything on your own". The details are
in [SOURCES.md](SOURCES.md).

**Changed since the October pitch.** The October pitch was *Terraform Docs, Quoted* (a docs-quoting tool). On
2026-11-23 Varnika switched to this agent, because the final project must be agentic ([packet/01-brief.md](packet/01-brief.md)).

## What makes it agentic, and where each part lives

| Part | Where | What it does |
|---|---|---|
| **Loop** | `agent/loop.py` `Loop.run` (line 383) | observes (one GET per board), decides (`classify` 67, `should_retry` 90), acts (writes the raw body and the state), records (trace and run record), stops (`decide_exit` 109) with one of four exits: finished, incomplete, budget_exhausted, error ([GATE.md](GATE.md) section 1) |
| **Budget** | `LIMITS` (line 29) | 5 boards, 8 requests, 120 s, 30 s per request, 20 MB per response; a flag may lower a budget, never raise it |
| **Tools + permission policy in code** | `agent/tools.py`, `agent/policy.py` | GET only, HTTPS, three allow-listed hosts and board paths (`ALLOWED_PATHS`, line 13), no redirects; reads only `config/ persona/ jobs/ fixtures/`; writes only new files in `jobs/`; a state write that drops seen ids needs `--approve-state-reset` — **the loop's tools only**: the gate, the proposal and the evaluation write their own files with ordinary Python, outside this policy ([packet/03-action-surface-map.md](packet/03-action-surface-map.md)) |
| **Memory / state** | `jobs/state/*.json` | seen ids and last ids per board, so each run reports new and gone postings; the gate's state is `state/gate-log.jsonl` and the decision files |
| **Stop condition** | `decide_exit` and the budgets | every board attempted, or a budget ran out. No model is asked whether it is done; the loop calls no model at all |
| **Human gate** | `final/gate.py` | a proposal of ≤10 postings is fingerprinted; only Varnika, at a real terminal, can approve / refuse / defer / escalate (`decide`), and only she, at a terminal, can `apply`; apply checks A1a–A9 ([CONTRACT.md](CONTRACT.md), [APPROVAL.md](APPROVAL.md)). The terminal check is a speed bump: code running as the same user can get past it (review finding 2) |
| **Independent checks** | `check_run.py`, `js5/recheck.py`, `final/trail.py` | recount each run from the raw bodies; re-check approved postings on the board after the decision; audit every written list back to a logged terminal decision, field by field and byte for byte (review finding 3) |

## Toolchain and exact commands

Python 3.9 or newer (tested on 3.9.6 and 3.12.14, macOS), nothing to install. A terminal only for `decide`/`apply`; network only for a new fetch; the Claude
Code CLI only for new labels or a new review. Full detail: [packet/08-artifact.md](packet/08-artifact.md).

```bash
git clone https://github.com/nikbearbrown/info-7375-prompt-engineering-for-generative-ai.git
cd info-7375-prompt-engineering-for-generative-ai/fall-2026/varnika-m/final-project

python3 -m unittest discover -s tests -t .        # Ran 166 tests ... OK
python3 -m final.controlled_failure               # the controlled failure, SEEDED, offline
python3 -m final.evaluate 2026-12-20T200432Z      # the evaluation (writes eval/RESULTS.md)
python3 -m final.claims                           # 16 claims recomputed from the records
python3 check_run.py jobs/runs/2026-12-20T200432Z.json
python3 -m final.gate show 2026-12-20T200432Z     # the review sheet the approver reads
```

Run them from this folder. They read only saved files: no network, no Claude, no key. They rewrite their own output
files (`controlled-failure/evidence/`, `eval/RESULTS.md`, `eval/results.json`, `claims-check.json`) with the same
content, so `git status` stays clean. If your shell sets `http_proxy`, also set `no_proxy=127.0.0.1,localhost`:
otherwise two of JS2's tests, which talk to a small local server, fail ([STRANGER-RUN.md](STRANGER-RUN.md)).

## What ran on 2026-12-20 (Eastern; all by Claude Code)

| Time | What | Result | Record |
|---|---|---|---|
| 14:49 | JS5 copied unchanged | 99 hashes equal; 138 tests OK | `fdd4817e`, [COPIED.json](COPIED.json) |
| 14:56 | contract, evaluation plan, 10 deliberate cases, controlled-failure **prediction**, before any new code | — | `0a8bdcdd` |
| 14:57 | 17 new tests, failing (no `final/` yet) | red | `cb5c26d6` |
| 15:01 | `final/`: flag v4, A1 at apply, trail audit, held-out draw | 155 tests OK | `271c2f7a` |
| 15:03 | **controlled failure (SEEDED)** | JS5's gate wrote a forged decision; the trail audit failed it on T3; the final gate refused it (A1a, A1b) | [controlled-failure/](controlled-failure/README.md) |
| 15:04:32 | **live fetch** (4 GET) | 725 + 315 + 32 = 1,072 postings; missing board 404 as designed; check_run SUPPORTED | `jobs/runs/2026-12-20T200432Z.*` |
| 15:04 | proposal `b34b48a4…` | 10 in the batch (7 flagged), 35 queued; skip rate 94.7% | [review sheet](runs/2026-12-20T200432Z/review-sheet.md) |
| 15:04–15:08 | held-out draw (10), a key bug found and fixed, S1 redrawn (1); supplementary set (6, not held out) | committed before labels | `a6e3bb2d`, `b248a12a`, `0461697b`; [FINDINGS F3](FINDINGS.md) |
| 15:05–15:08 | 17 Claude judge labels (`claude -p`, no tools) | all accepted; USD 0.80 | `eval/heldout/labels*/` |
| 15:09 | evaluation | see below | [eval/RESULTS.md](eval/RESULTS.md) |
| 15:15 | `decide` and `apply`, the plain commands, from Claude Code's shell | both refused (A1; A1b, A1a, A2); nothing written. This shows the commands refuse a shell with no terminal, not that the agent cannot get past the gate (review finding 2) | [evidence/](evidence/claude-shell-cli-decide-apply-refused.txt) |
| 15:22–15:32 | clean-clone runs in place of a stranger (Python 3.9.6 and 3.12.14; the folder alone) | found a Python 3.12 bug in the fetch tool, fixed test first; 158 tests OK on both; `git status` clean | [STRANGER-RUN.md](STRANGER-RUN.md), `b0d43d04`, `4d36b209`; [FINDINGS F9](FINDINGS.md) |
| 15:35–15:44 | predictions committed, then one read-only Claude review of that commit | 10 findings, saved unedited | `3345fb40`, `46dc78b4`, [review/](review/HOW.md) |
| 15:45–15:57 | the findings judged (all 10 genuine, by Claude Code); 4 fixed in code, tests first; the claims of the rest corrected; a last clean-clone run | 166 tests on 3.9.6 and 3.12.14; claims 16 of 16; `git status` clean | [review/JUDGMENTS.md](review/JUDGMENTS.md), `2cd2610d`, `ba59064d`, `8cdf58f3`; [STRANGER-RUN.md](STRANGER-RUN.md) run 7 |

**Evaluation (pass lines fixed before tuning, [eval/PLAN.md](eval/PLAN.md)):** H1 on the held-out set **not tested**
(no item of those kinds was drawn) · H2 held-out passes but **cannot fail** (1 FIT, kept; it is in the queue, not today's batch) · **9 of the 11 held-out postings were already in an earlier fetch** ([eval/PLAN.md](eval/PLAN.md), Amendment 3; claim C16) · supplementary (not held out) H1 pass, H2 pass
with 1 FIT lost to an over-cautious flag ([FINDINGS F4](FINDINGS.md)) · skip rate 94.7% · JS5's 25 must-skip items still
skipped · all 10 deliberate cases behaved as written beforehand, including the 3 known limits that get through.

## What did not run

- **Varnika's gate decision.** Proposal `b34b48a4…` is pending; no apply-later list exists; the trail audit has nothing
  real to audit. To make one before it expires (2026-12-21 15:04 Eastern), at her own terminal:
  `python3 -m final.gate decide 2026-12-20T200432Z`, then a re-check fetch, then `python3 -m final.gate apply ...`
  ([packet/08-artifact.md](packet/08-artifact.md), "Live").
- **A stranger run.** No stranger was available (Varnika's answer). [STRANGER-RUN.md](STRANGER-RUN.md) records the
  clean-clone test Claude Code ran instead, and leaves her own run to her.
- **Human labels** on the held-out set (a Claude judge labeled it), and **Varnika's review** of today's code and documents.
- **Varnika's own review of today's code and documents.** Her part so far: she judged the review's 10 findings
  ([review/JUDGMENTS.md](review/JUDGMENTS.md), about 16:35), wrote her Gap Account lines, **withheld** the sign-off,
  and decided **NARROW** ([packet/09-audit-note.md](packet/09-audit-note.md),
  [packet/10-transfer-reflection.md](packet/10-transfer-reflection.md), about 16:50).
- **A second review** of the fixes made after the first one.
- **The demo's upload and link.** The film is built (3:10, computer voice reading Varnika's approved script, Brutalist,
  rebuilt 18:00 after her one timing request); Varnika watched it: "looks good" (18:06), and uploaded it: <https://youtu.be/K_7tksBwnZk>. Details in [DEMO.md](DEMO.md).

## The packet (Chapter 15)

[01 brief](packet/01-brief.md) · [02 data boundary](packet/02-data-boundary.md) · [03 action-surface map](packet/03-action-surface-map.md) ·
[04 plan](packet/04-plan.md) · [05 gates](packet/05-gates.md) · [06 premortem](packet/06-premortem.md) ·
[07 evidence](packet/07-evidence.md) · [08 artifact](packet/08-artifact.md) · [09 audit note](packet/09-audit-note.md) ·
[10 transfer reflection](packet/10-transfer-reflection.md). Also: [FINDINGS.md](FINDINGS.md), [CLAIMS.md](CLAIMS.md),
[SOURCES.md](SOURCES.md), [FRICTIONAL.md](FRICTIONAL.md), [STRANGER-RUN.md](STRANGER-RUN.md), [DEMO.md](DEMO.md).

Three links leave this folder: [packet/01-brief.md](packet/01-brief.md) (two) and [SOURCES.md](SOURCES.md) (one) point
to Varnika's film notes in `../final-project-film/` (the October pitch and the switch from Terraform). They resolve on
GitHub, not inside the Canvas zip. Every other link stays inside this folder.

## The three devices

**The gate** (the contract and tests written before the implementation): [CONTRACT.md](CONTRACT.md), [eval/PLAN.md](eval/PLAN.md)
and [eval/deliberate.json](eval/deliberate.json) in `0a8bdcdd`, and [tests/test_final.py](tests/test_final.py) in `cb5c26d6`,
both before `final/` existed (`271c2f7a`). **Written by Claude Code**, from Varnika's JS5 contract and her scope choices;
she did not write a test. The review found what this contract and these tests missed (finding 2: the agent can get past
the terminal check; finding 3: the trail audit did not bind a list's contents); see [review/JUDGMENTS.md](review/JUDGMENTS.md).

**The sign-off:** in [packet/09-audit-note.md](packet/09-audit-note.md). Claude Code drafted what was checked and what
was not; Varnika **withheld** it, in her own words, because she has not reviewed the updated code and documents herself
and the fixes after the review were not reviewed again.

**The driver's seat:** in [packet/10-transfer-reflection.md](packet/10-transfer-reflection.md): what Claude did, what
Varnika did, and why the decision, the signature and the gate stay hers.
