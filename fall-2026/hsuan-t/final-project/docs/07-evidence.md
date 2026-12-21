# 07 · Evidence

Packet document 7 of 10 ([index](README.md)). Drafted by Claude on 2026-12-20. Every claim below
names the command that produced it and the file where the output is saved. Four kinds of evidence
are kept apart, as the brief asks. All commands run from `final-project/`.

## A. Code inspection (read, not run)

| Claim | Where to read it |
|---|---|
| The model never decides apply or skip; code does | `agent/decide.py` `decide`; `agent/run.py` (Claude's reply goes through `extraction.py` and `quote_check.py` first) |
| The run's stop is decided by code | `agent/run.py` exits; GATE §3 |
| `claude -p` runs with every tool off | `agent/claude/cli.py` `command()` |
| The gate binds each card's decision to that card's hash (and keeps the whole-list fingerprint) | `agent/gate.py` `card_hash`, `fingerprint`, `check`; `tests/test_gate_per_card.py` |
| Gate contract and tests came before implementation (R36) | `git log --oneline -- .`: `f174f8a` before `0dd086f` |
| Held-out split came before tuning (R29) | split `e7e0a95` before dev runs `b8a0114` and the fix `ca74168` |

## B. Fixture output (code on SEEDED or saved data, no model)

| Command | Observed result | Saved at |
|---|---|---|
| `.venv/bin/python -m pytest -q` | 144 passed (2026-12-20T20:23:16Z, after the pause switch) | `evidence/f11-pause-pytest.txt` |
| `.venv/bin/python -m pytest -q` | 164 passed (after the audit fixes, `ba146ac`) | `evidence/audit-fix-pytest.txt` |
| `.venv/bin/python -m pytest -q` | 178 passed (after the per-card gate, `eab9385`) | `evidence/gate-per-card-pytest.txt` |
| same, on a clean copy of the tracked files | 178 passed (new venv, README steps) | `evidence/clean-copy-pytest.txt` |
| `scripts/redecide_saved.py` | 90 saved evaluation rows re-decided with the fixed code: no change | `evidence/audit-fix-F7-F17-redecide.txt` |
| same, earlier Features | 142 passed (F9, F10) | `evidence/f9-pytest.txt`, `evidence/f10-pytest.txt` |
| `.venv/bin/python eval/recompute.py runs/<run>` (imports no agent code) | dev run 2: recall 1.0, precision 0.6, agreement 0.867; held-out: recall 1.0, precision 0.5, agreement 0.833, baseline 0.8, made-up quotes 0 | `evidence/f11-recompute.txt` |
| `python3 scripts/check_links.py` | every relative link in the packet resolves | `evidence/f11-check-links.txt` |
| `python3 scripts/check_packet.py` | every brief sub-item found by name | `evidence/f11-check-packet.txt` |

## C. Model output (real `claude -p` replies, model `claude-sonnet-5-5`)

| Command | Observed result | Saved at |
|---|---|---|
| `.venv/bin/python eval/run_eval.py --side held_out` (run once) | 30 postings, 15 Claude calls, 0 made-up quotes, 0 `needs_isaac` | `runs/eval-held_out-2026-12-20T195749Z/` |
| `.venv/bin/python eval/run_eval.py --side dev` (twice) | 14 calls each; 2 postings changed verdict between runs with no related change | `runs/eval-dev-*` |
| `.venv/bin/python eval/failure_cases/run_cases.py` | 8 SEEDED cases: 6 held, 1 fooled (depth), 1 open (years under Preferred) | `runs/SEEDED-failure-cases-2026-12-20T200111Z/` |
| `python3 failure/trigger.py planted`, then `recovery` | PLANTED quote caught, `needs_isaac`; clean rerun `apply` | `failure/evidence/` |
| `.venv/bin/python -m agent run --seeded data/seeded --out runs/SEEDED-e2e` | `finished`, 1 card, gate answer `defer` (nobody at the terminal) | `runs/SEEDED-e2e/` |
| `bash audit/run_reviewer.sh` | the audit reviewer's findings | `audit/reviewer-raw.txt` |

## D. Human observation

| Observation | By | Where |
|---|---|---|
| 60 hand labels (11 apply, 49 skip) with step and reason | Isaac | `labels/labels.csv`, `labels/labels_b2.csv` |
| Rule decisions D19, D21–D27 | Isaac | task log `DECISIONS.md` |
| Recovery review | Isaac (answers in chat, typed by Claude) | [failure/RECOVERY_REVIEW.md](../failure/RECOVERY_REVIEW.md) |
| Audit verdicts | Isaac (answers in chat, typed by Claude) | [09-audit-note.md](09-audit-note.md) |
| Stranger run | not done: no one else ran it | [STRANGER-RUN.md](../STRANGER-RUN.md) |

## Limits of this evidence

The full list is [EVAL_REPORT.md](../EVAL_REPORT.md) §7. Two points matter most here:

- **Held-out missed the precision line** (0.50 against 0.70). The gap to the baseline is one
  posting of 30, inside the model's own run-to-run variation.
- **The held-out set was not blind to rule design.** The split (`e7e0a95`) came after Isaac's rule
  changes D21–D26, and those changes came from his thinking while he labelled postings that later
  fell on both sides. After the split, nothing was tuned on held-out; before it, the rules were
  shaped by all 60 postings. This makes the held-out numbers more optimistic than a truly unseen
  set would give.
- **Rule questions found after held-out are left unchanged** (ISSUES 3.1, 9.1, 9.2; D29), so the
  held-out result stays a clean test. Audit fixes made after held-out changed no saved verdict
  (`evidence/audit-fix-F7-F17-redecide.txt`).
