# 07 · Evidence

**Previous:** [06 premortem](06-premortem.md) · **Next:** [08 artifact](08-artifact.md)

Exact commands and observed results. Each item is labeled by kind:
**[code]** code inspection · **[fixture]** output of tests or scripted inputs (no model) ·
**[model]** live model output · **[human]** my own observation or decision.

## Tests written before code (the gate device)
| Kind | Command | Observed | Saved |
|---|---|---|---|
| [fixture] | `.venv/bin/python -m pytest -q` on v1 stubs | 54 failed | [evidence/00](../evidence/00-tests-before-implementation.txt), `2b73bd9d` |
| [fixture] | same, after the v1 core | 54 passed; `git diff --stat -- tests` empty | [evidence/01](../evidence/01-tests-after-implementation.txt), `5fe0e1cb` |
| [fixture] | same, on v2 stubs | 50 failed, 63 passed | [evidence/09](../evidence/09-v2-tests-before-implementation.txt), `4838805c` |
| [human] | my own test, written by hand before v2 code | 1 failed (not implemented) | [tests/test_pavan.py](../tests/test_pavan.py), `5732ad75` |
| [fixture] | same, after the v2 implementation | 114 passed; `git diff --stat -- tests` empty | [evidence/10](../evidence/10-v2-tests-after-implementation.txt), `ca0043a5` |

One test was edited after implementation, as a logged decision: DECISIONS 19 (held-out count 5 → 10).

## Permission policy, live
| Kind | Command | Observed | Saved |
|---|---|---|---|
| [model] | `.venv/bin/python scripts/probe_tools.py` | `NO_TOOLS`, 1 turn | [evidence/03](../evidence/03-tools-off-probe.txt) |
| [model] | `.venv/bin/python scripts/probe_mcp.py` | our MCP tool returned a secret token; built-in file reading still `NO_TOOLS` | [evidence/07](../evidence/07-mcp-probe.txt) |

## Evaluation (cause, citation support and abstention scored separately)
| Kind | Command | Cause | Abstention | Notes |
|---|---|---|---|---|
| [model] | `python -m citeline.run --split dev` (v1) | 18/21 | — | dev-07 wrong 3/3 |
| [fixture] | `… --split dev --model baseline` | 2/7 | — | `dependency_failure` 7/7 |
| [model] | `… --split heldout` (v1), set 1 | 15/15 | 11/15 | [report](../results/heldout-claude-20261215T160742Z/report.md) |
| [fixture] | baseline, set 1 | 1/5 | 0/5 | [report](../results/heldout-baseline-20261215T160736Z/report.md) |
| [model] | `… --split dev --version v2` | 21/21 | — | seen 21/21 · [evidence/11](../evidence/11-v2-dev-run.txt) |
| [fixture] | baseline, set 2 | 1/5 | 0/5 | [evidence/12](../evidence/12-heldout2-baseline.txt) |
| [model] | frozen v1, set 2 | 15/15 | 12/15 | [evidence/13](../evidence/13-heldout2-v1.txt) |
| [model] | v2, set 2 | 15/15 | 14/15 | seen 30/30 · [evidence/14](../evidence/14-heldout2-v2.txt) |
| [human] | predictions before each held-out run | set 1: too pessimistic; set 2: all within range | [PREDICTIONS.md](../PREDICTIONS.md) |

Held-out set 2: ho-06..ho-10 and abl-06..abl-10, commands in [08 artifact](08-artifact.md#reproduce-the-evaluation).
The deliberate failure cases are the 10 ablated twins (correct answer: not enough evidence) and the hard incidents
where symptom lines outnumber cause lines.

## Controlled failures
| | Kind | What broke on purpose | Caught by | Saved |
|---|---|---|---|---|
| A | [fixture] | evidence card changed after it was shown | gate hash check: decision rejected | [evidence/05](../evidence/05-controlled-failure-tamper.txt) |
| B | [model] | 5-call budget for a 21-call job | loop stopped itself: `budget_calls` after exactly 5 | [evidence/04](../evidence/04-controlled-failure-budget.txt) |
| C | [fixture] | garbage answers; an invented line | 1 retry then `contract_broken` → gate; checker grounding | [evidence/06](../evidence/06-controlled-failure-contract.txt) |
| **D** | [fixture] + [model] + [human] | **the premortem**: symptom lines named as cause, on v2 | citation support (seen passed) → gate → I refused → real v2 re-run `db_slow` 3/3 → I approved | prediction `30f6c5ab`; [evidence/15](../evidence/15-controlled-failure-premortem-trigger.txt), [16](../evidence/16-controlled-failure-premortem-recovery.txt) |

A, B and C were **not** predicted in writing before they were triggered; D is the controlled failure in the
assignment's sense (predicted first, triggered, caught, recovered with review).

## Human observation
- [human] dev-02's answer key checked by hand before committing (line 13 cause, line 15 symptom).
- [human] 12 gate decisions with my reasons ([05 gates](05-gates.md)).
- [human] v2 on dev-07 read all 70 lines; my guess that v2 avoided the misleading lines was **wrong**.
