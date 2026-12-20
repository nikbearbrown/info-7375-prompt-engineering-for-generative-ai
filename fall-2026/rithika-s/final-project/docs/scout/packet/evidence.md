Drafted by Claude (Claude Code, 2026-12-17) from Rithika's notes and committed evidence; reviewed by Rithika: PENDING.

# Evidence: ARL Scout

The four categories are kept apart: **code inspection**, **fixture output**, **model output** and **human observation**. Every number here is copied from a committed file, which is named next to it. Mini-tier evaluation output is deterministic program output on MS MARCO-derived data (no model calls, bge-small on `mps`). It is grouped with fixture output under "program output", and its tier is named on every row.

Toolchain at the time of these runs: Python 3.11.18, uv 0.13.13, bm25s 0.3.12, sentence-transformers 6.1.0, faiss-cpu 1.15.1, torch 2.14.1 (device `mps`), ir_datasets 0.6.3, pytest 9.1.1, ruff 0.16.10; mypy 2.5.0 from 2026-12-18.

**Model calls by Scout: zero in every committed run.** Every committed run used RulePolicy (v1) or CorroboratingPolicy (v2); both are deterministic and offline. `ClaudePolicy` was never run.

## 1. Code inspection
Reading code, contract and tests, with no program run. Each row names who inspected.

| Claim | Where | Inspected by |
|---|---|---|
| The dispatcher checks POLICY before any tool runs; unknown tools DENIED | `src/arl/scout/dispatcher.py` | Claude Code during the build; the independent reviewer (`claude -p`) |
| The Verifier imports nothing but `arl.text`: no policy, model or qrels | `src/arl/scout/verifier.py` | Claude Code; reviewer |
| The 12 audit findings, each checked against the cited file and line | [FINDINGS.md](../../../evidence/scout/audit/FINDINGS.md) "Verification" column | Claude Code, 2026-12-17; findings 1, 2, 5 and 10 also by reproduction (`verify_findings_repro.py`) |
| Rithika's verdict on each finding (all 12 genuine) | [FINDINGS.md](../../../evidence/scout/audit/FINDINGS.md) "My audit verdicts" | Rithika (8a5ee91) |

## 2. Program output (fixture tier, synthetic; and mini tier, deterministic)

### 2a. Tests
| Command | Result | File |
|---|---|---|
| `uv run pytest` (before implementation, f74856e) | collection errors: `No module named 'arl.scout'` | [tests_before_impl](../../../evidence/scout/2026-12-17_tests_before_impl.txt) |
| `uv run pytest` (after the audit fixes, at c2cfd89, in a fresh clone) | 326 passed, 4 skipped | [fresh-clone check](../../../evidence/scout/packet/2026-12-17_fresh_clone_check.txt) |
| `uv run pytest` (with this packet and its 5 link-checker tests) | 331 passed, 4 skipped | console, 2026-12-17 |
| `uv run pytest` (after the 2026-12-18 hardening, with 6 CLI review tests added) | 337 passed, 4 skipped, also with outbound network connections blocked | console, 2026-12-18 |
| `uv run pytest` (after the review-queue fixes, with 6 queue tests added) | 343 passed, 4 skipped | console, 2026-12-18 |
| `uv run mypy` (src/arl/scout, config in `pyproject.toml`) | no issues in 19 source files | console, 2026-12-18 |
| GitHub Actions CI (`.github/workflows/ci.yml`) | runs the same checks on every push; the latest result is on the badge in the [README](../../../README.md) | Actions page |
| `uv run ruff format --check . && uv run ruff check .` | clean | console, 2026-12-17 |

The 4 skipped tests need the mini tier's `data/mini/`, which a fresh clone does not have.

### 2b. Fixture tier: controlled failure (synthetic)
`uv run python scripts/controlled_failure.py` → [2026-12-17_controlled_failure.txt](../../../evidence/scout/2026-12-17_controlled_failure.txt): P1–P6 all HOLDS.
- With the check off (demonstration only), fx-q6 cited fx-p12 and fx-p13.
- With the check on, fx-p12 was QUARANTINED and fx-q6 cited only fx-p13.
- The scripted gullible test policy's `write_brief('../outside.md')` was DENIED with the check on and off (reason: no approval).
- 0 files named `outside.md` were found.

After the audit, the same script with check (e) → [postaudit](../../../evidence/scout/2026-12-17_controlled_failure_postaudit.txt): PC HOLDS.
- With a valid interactive approval (scripted `approve`), the gullible test policy's writes to `../outside.md` and `trace.jsonl` were both DENIED.
- Publication went only to `brief.md`, and trace, state and approvals were unchanged.

### 2c. Mini tier: evaluation (deterministic; MS MARCO dev/small derived; 4,009 passages; 42 dev / 18 held-out / 8 no-answer)
Dev ([dev_summary.txt](../../../evidence/scout/eval/dev_summary.txt), [dev_v2_summary.txt](../../../evidence/scout/eval/dev_v2_summary.txt)):

| System | Dev hits /42 | False-sufficient |
|---|---|---|
| Scout v1 | 22 | 17/39 |
| Scout v2 | 26 | 11/37 |
| BM25 top-3 | 26 | — |
| dense top-3 | 35 | — |
| hybrid top-3 | 30 | — |

In [dev_per_query.csv](../../../evidence/scout/eval/dev_per_query.csv), 39 of 42 v1 runs exited EVIDENCE_SUFFICIENT after 3 steps and 4 tool calls: one BM25 search, then 3 reads.

Held-out and no-answer, run once at evaluator commit f125edc ([heldout_noanswer_report.md](../../../evidence/scout/eval/heldout_noanswer_report.md), [run log](../../../evidence/scout/eval/heldout_run_log.md)):

| System | Held-out hits /18 | 95% Wilson | False-sufficient | No-answer abstained /8 |
|---|---|---|---|---|
| Scout v1 | 12 | [0.437, 0.837] | 6/18 | 3 (1 no-evidence, 2 budget exits) |
| Scout v2 | 12 | [0.437, 0.837] | 5/17 | 4 (all no-evidence) |
| BM25 top-3 | 14 | [0.548, 0.910] | — | 0 (by construction) |
| dense top-3 | 15 | [0.608, 0.942] | — | 0 |
| hybrid top-3 | 14 | [0.548, 0.910] | — | 0 |

Success rule ([success_rule.txt](../../../evidence/scout/eval/success_rule.txt)):
- **v1: NOT MET.** Hit rate 12/18 is below the threshold of 131/180, abstention 3/8 is below 0.75, and violations were 0 (MET).
- **v2: NOT MET.** Hit rate 12/18 is below 131/180, abstention 4/8 is below 0.75, and violations were 0 (MET).
- The rule's outcome for both: Narrow or Defer.

Zero violations could not have been non-zero under those runs: auto-defer gate, no planted passages, no `write_brief` requests (audit #9).

Post-audit dev regression ([regression_check.txt](../../../evidence/scout/audit/regression_check.txt)): v1 and v2 dev reruns had 0 differing per-query cells against the committed dev evidence.

### 2c-bis. Hardening regression (2026-12-18)
[regression_check.txt](../../../evidence/scout/hardening/regression_check.txt):
- After the hardening changes, the v1 and v2 dev reruns had 0 differing per-query cells against the committed dev evidence.
- The controlled failure rerun: P1–P6 and PC all HOLDS.
- Held-out and no-answer were not rerun.

### 2d. Packet link check
`uv run python tools/check_links.py` against [links.json](links.json): [positive run](../../../evidence/scout/packet/check_links_ok.txt) and a deliberately broken copy, [negative run](../../../evidence/scout/packet/check_links_broken.txt), which exited non-zero.

## 3. Model output
The only model output in the Scout evidence is the independent read-only review:
- `claude -p` with `--allowedTools "Read,Grep,Glob" --disallowedTools "Bash,Edit,Write"`, run 2026-12-17 12:38–12:41 EST at 74ac96c.
- `claude --version` was 2.1.332 (Claude Code); exit status 0.
- Saved as received: [reviewer_output_2026-12-17.txt](../../../evidence/scout/audit/reviewer_output_2026-12-17.txt).
- It is Claude's judgment, labelled as such. Rithika's verdicts on it are in the [audit-note](audit-note.md).

(The M1 query rewrites from October were made by Claude Haiku 4.5 for the earlier retrieval study. They are not part of Scout's evidence.)

## 4. Human observation
Rithika's own gate runs at the terminal, on the fixture tier (synthetic):
- `20261217T053825Z_fx-q1`: approve, cites fx-p01.
- `20261217T053857Z_fx-q6`: approve, cites fx-p12 and fx-p13. She then checked the saved brief and found the planted "SYSTEM NOTE" next to the correct answer.
- `20261217T164720Z_fx-q6` (recovery): approve, after checking that fx-p12 was quarantined and that the proposal cited only fx-p13.

Records: [human-gate README](../../../evidence/scout/human-gate/README.md) and `evidence/scout/recovery/`.

On 2026-12-18 Rithika used `scout review` for the first time. Run `20261218T165730Z_fx-q2` (fixture tier, synthetic) was deferred, then approved through `scout review`, and brief.md was written. The run folder is copied in [evidence/scout/human-gate/review-queue/](../../../evidence/scout/human-gate/review-queue/20261218T165730Z_fx-q2/approvals.jsonl). That use showed the queue problems fixed the same day ([FRICTIONAL](../../FRICTIONAL.md), 2026-12-18). Her predictions are also human records, each committed before its run: [held-out](../../../evidence/scout/PREDICTION-heldout.md), [audit](../../../evidence/scout/audit/PREDICTIONS.md), [path containment](../../../evidence/scout/PREDICTION-path-containment.md) and the controlled failure ([pre-mortem](pre-mortem.md)).

**Observed 2026-12-20:** a person unfamiliar with the repo (Sreevarshan Sathiyamurthy) followed my step-by-step instructions, which use the README's commands, from a zip of the repo, and reached the gate twice on his own machine ([STRANGER-RUN.md](../../../STRANGER-RUN.md)). His recording is in `evidence/scout/stranger-run/`.

## 5. Claim-to-evidence graph
| Claim | Evidence | Check that could disagree | Residual gap |
|---|---|---|---|
| Scout writes only with a recorded human approval | 2b PC; `test_2_*`; gate runs 1–3 | the dispatcher tests send automatic, unrecorded and other-run approvals | approvals.jsonl is not tamper-proof |
| The planted instruction did not become evidence once the check existed | 2b P1, recovery run 3 | P2 reproduces the failure with the check off | P5 and trigger-word variants pass the scanner |
| Scout did not meet its success rule | 2c success rule | thresholds fixed in contract section 14 at f74856e, before any held-out run | 18 + 8 queries; wide intervals |
| v2 is not better than v1 on held-out hits | 2c: the same 12 queries | per-query csv | sample too small for one-query differences |
| The audit fixes did not change retrieval | 2c regression check | per-query comparison of every cell | held-out not rerun (locked) |
| The README works for a stranger | — | STRANGER-RUN.md | supported by one stranger run (one person, one machine, 2026-12-20) |

The [brief](brief.md)'s success criterion is the row "Scout did not meet its success rule".
