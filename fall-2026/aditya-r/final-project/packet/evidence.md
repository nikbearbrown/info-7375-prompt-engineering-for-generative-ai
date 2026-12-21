# 7. Evidence

Status: drafted by Claude (Opus 5.5) on 2026-12-18 from the commands and files it ran and read. Each
row separates four kinds of evidence, as the brief requires: code inspection, fixture output (tests
on synthetic inputs), model output, and human observation. Human observations are Aditya's and are
quoted. The residual gaps column feeds the "Not checked" line of the sign-off in the
[audit note](audit-note.md). Links: [brief](brief.md) · [gates](gates.md) · [plan](plan.md) ·
[pre-mortem](pre-mortem.md) · [artifact](artifact.md) · [transfer reflection](transfer-reflection.md).

## 7.1 Claim-to-evidence graph

| # | Claim | Producing mechanism | Evidence (kind) | Decision owner | Residual gap |
|---|---|---|---|---|---|
| C1 | The raw record is append-only and verified by SHA-256 before anything is derived | `store.py` triggers, `verify_raw` | Code: [daythread/store.py](../daythread/store.py). Fixture: `test_h1_*` in Aditya's [acceptance tests](../tests/acceptance/test_h1_raw_store.py). Observed on the demonstration database: `verify_raw` ok ([demo evidence](../runs/demo/controlled-failure-20261218/EVIDENCE.md)) | Aditya (H1 contract) | Someone with file access can replace the whole database. The hash shows a change but cannot prevent one |
| C2 | Evidence quotes are exact substrings of a verified client turn | `propose_observation`, automatic evidence in `run_checks` | Fixture: `test_h2_*`. Model output: in the held-out workflow, every one of 18 review items was attributed and source-linked, with 0 attribution failures ([workflow.json](../eval/results/final/workflow.json)) | Aditya (H2) | Interpretation: the right words can still be read wrongly |
| C3 | The checker scores only verified client sentences, and a missing or failing checker blocks action visibly | `run_checks`, `_score_rows` | Fixture: `test_h3_*`, including unscored rows (`needs_review`, never `no_concern`). Without a model, 6 model tests skip and nothing is faked ([VERIFICATION](../VERIFICATION.md) V-13) | Aditya (H3) | — |
| C4 | A decision binds to the exact snapshot that was requested and shown, and a stale or reused request is refused | `review_snapshot`, `decide` | Fixture: `test_h4_*`, Claude's `test_c03`, `test_c06`. Human observation: in Aditya's demonstration, a second approve with a used request was refused with `snapshot_request_consumed` (event 12) | Aditya (H4, the coordinator) | A recorded request is not proof that a person read the page (gates §5.3) |
| C5 | Only a current, approved, unexpired proposal can produce one simulated receipt | `execute` | Fixture: `test_h5_*`, `test_c08`. Human observation: in the demonstration, the old proposal was refused (`superseded_proposal`), the receipt was written only after a fresh approval, and a repeat was refused (`already_executed`). The digest recomputed from the database equals the approval's and the receipt's | Aditya (H5) | The receipt is local. Nothing tests a real delivery channel, because none exists |
| C6 | The loop stops on budget or completion, never on model prose | `run_session` | Code: [daythread/api.py](../daythread/api.py). Fixture: Claude's `test_c09_loop_budget` (20 turns, 40 calls, one transient retry) | Aditya (C8 budgets) | — |
| C7 | The summary-only path loses the fall, and the raw-sentence check catches it independently of the summary text (narrowed 2026-12-20, R2-08: both paths use the same model and rules, and the damaged summary is a fixed string, `SUMMARY_DAMAGED` in server/scenarios.py, so a checker fault would not be caught) | Lab endpoint, `summary_only_concerns`, `run_checks` | Model output: damaged summary → no concern, raw sentence 0.999779 ≥ 0.05. Human observation: Aditya's run, session `lab-f986b77f`. Prediction P-01 was committed before any model existed | Aditya (PM-1) | One sentence. The damaged summary is not stored; it was recomputed afterwards |
| C8 | The fine-tuned model alone beats the frozen keyword baseline on held-out data under D4 | `eval/final.py` | Model output: F2 90/101 = 0.891 vs 50/98 = 0.510; recall 18/20; FPR 3/20 ([REPORT](../eval/results/final/REPORT.md)). Run once, under the committed freeze, seal MATCH, leakage 0/0 | Aditya (D4) | Same model family. 40 rows. FPR exactly at the limit |
| C9 | The full workflow meets D6 | `eval/final.py` workflow | Model output: **not met**. 16/20 positives reached review (17 required). The other automated D6 checks passed | Aditya (D6) | The cause was identified after the run (the unroutable flag). It was not fixed, and the result stands |
| C10 | The rules suppress only, and do not hide true concerns | `rules.evaluate`, `rules.route` | Code: [daythread/rules.py](../daythread/rules.py). Model output on held-out data: 0 positives suppressed by a rule, 1 false alarm removed. The router, though, dropped 2 flagged positives to `needs_review` ([posthoc](../eval/results/posthoc/heldout_posthoc.json)) | Claude's design, accepted by Aditya with the architecture | Rules written with the templates in view; held-out n = 40 |
| C11 | Nothing leaves the machine | no network code; loopback server | Code inspection: no HTTP client in `daythread/` or `server/`; the server binds 127.0.0.1. The policy refuses any target other than `internal:care-team-queue` (`test_c05`) | Aditya (brief: never send) | Not checked by network monitoring |
| C12 | The held-out set was not seen by the development assistant before the final run | protocol, isolation, seal | Recorded process: SEAL.md (2026-12-17, before training data); only `verify` was run before the final evaluation; the freeze was committed before the file was opened. Human observation: Aditya's seal commit, 0 labels corrected | Aditya | Self-reported by the development assistant; no technical barrier stopped it from reading the file |
| C13 | The project runs from a fresh clone with the documented commands | README, `start.sh`, `model_package.py` | Fixture: a fresh local clone, with the 4 suites green with and without the model, the server answering and the Lab working ([VERIFICATION](../VERIFICATION.md) V-13). Stranger run, 2026-12-19, on a second Mac: 122/122 tests, model checksum match, dashboard up; the controlled failure and recovery done by the tester ([STRANGER-RUN](../STRANGER-RUN.md), V-16) | Aditya (stranger run: Kshitij) | Claude Code did the stranger-run install, on a warm uv cache. Nobody has installed it by hand on a clean machine |
| C14 | Day 2 retrieves an exact Day 1 observation without the client repeating it (Aditya's success criterion, brief B2) | none | **Not met.** No code, test, fixture or demonstration (added 2026-12-20, R2-03). `get_observations(client_id)` can list a client's observations, but no loop step, endpoint or scenario uses it across days | Aditya (B2) | The criterion is unmet. Building it was out of scope for the remediation (Aditya, 2026-12-20) |

## 7.2 Commands and observed results

### Code inspection (what was read, not run)

| What | Where | Observation |
|---|---|---|
| Rules can only suppress | [daythread/api.py](../daythread/api.py) `_score_rows` | `final = "no_concern"` if not flagged or any rule fires; otherwise `"concern"` if `rules.route` finds a concern type, else `"needs_review"` |
| Unroutable flags create no review item | `run_checks` | review items are created only for `final == "concern"` (INTERFACE.md §10, written 2026-12-18 before the held-out run) |
| Policy allowlist | [daythread/policy.py](../daythread/policy.py) | one action type and one internal target, with an exact payload schema |

### Fixture output (tests on synthetic inputs)

```bash
.venv/bin/python -B -m unittest discover -s tests/acceptance -t .   # Ran 19 tests ... OK      (2026-12-18)
.venv/bin/python -B -m unittest discover -s tests/claude -t .       # Ran 67 tests ... OK
.venv/bin/python -B -m unittest discover -s tests/unit -t .         # Ran 28 tests ... OK
.venv/bin/python -B -m unittest discover -s tests/server -t .       # Ran 8 tests ... OK
```

The acceptance suite also ran inside the held-out evaluation: "Ran 19 tests … OK", 0 skipped
([summary.json](../eval/results/final/summary.json)).

### Model output

| Run | Command | Observed |
|---|---|---|
| Training (Aditya's run, by his account) | `.venv/bin/python -B -m train.finetune --max-dev-fpr 0.15` | epoch 2, threshold 0.05, `constraint_met` true ([run.json](../runs/training/20261218T193357Z/run.json)) |
| Development scoring | `.venv/bin/python -B -m eval.score --split dev` | fine-tuned 159/24/136/1, F2 0.966; keyword F2 0.601; untrained 0.833 |
| Challenges (the five deliberate failure cases; table in README, "Deliberate failure cases") | `.venv/bin/python -B -m eval.score --split challenges` | fine-tuned alone wrong on CH-3 and CH-5 (3/5 correct); keyword wrong on all 5; untrained flags all 5; workflow 5/5, with CH-3 and CH-5 rescued by rules written with them in view |
| Shortcut probes (development) | `.venv/bin/python -B -m eval.diagnose_shortcuts` | appending "I had nothing else." flagged 36 of 96 cleared negatives |
| Freeze | `.venv/bin/python -B -m eval.final freeze` | [eval/FREEZE.json](../eval/FREEZE.json), commit `c1149c92` |
| Dry run (development) | `.venv/bin/python -B -m eval.final dry-run` | reproduced the committed development predictions exactly; workflow 319/320 ([dryrun-dev](../runs/eval/dryrun-dev/REPORT.md)) |
| Seal | `python3 -B eval/seal_heldout.py verify ~/DayThread-sealed/heldout-v1.jsonl` | `MATCH` |
| **Held-out (once)** | `.venv/bin/python -B -m eval.final run --heldout ~/DayThread-sealed/heldout-v1.jsonl` | see the tables below; commit `25b6c787` |
| Second attempt | same command | refused: "an attempt already exists" |

Held-out, model only (20 positive, 20 negative):

| Method | TP | FP | TN | FN | Precision | Recall | FPR | F2 |
|---|---|---|---|---|---|---|---|---|
| Keyword (frozen) | 10 | 8 | 12 | 10 | 10/18 | 10/20 | 8/20 | 50/98 = 0.510 |
| Untrained (0.5) | 20 | 20 | 0 | 0 | 20/40 | 20/20 | 20/20 | 100/120 = 0.833 |
| Fine-tuned (0.05) | 18 | 3 | 17 | 2 | 18/21 | 18/20 | 3/20 | 90/101 = 0.891 |

Fine-tuned by case type: true_concern 11/12 caught; unfamiliar_wording 7/8; negation 0/5 false
alarms; other_person 0/5; near_match 1/5; hard_negative 2/5. Both misses are confusion rows.

Workflow (model plus rules): TP 16, FP 2, TN 18, FN 4; 34/40 correct. FN = 2 model misses + 2
flagged-but-unroutable. FP = 2 (1 hard_negative, 1 near_match); 1 hard_negative was rescued by the
`remote_history` rule.

### Human observation (Aditya's, quoted)

| Date | Observation | Where recorded |
|---|---|---|
| 2026-12-17 | Held-out labels reviewed: "0 labels corrected, 0 edited" (seal commit) | [eval/heldout/SEAL.md](../eval/heldout/SEAL.md), FRICTIONAL |
| 2026-12-18 | Review round 1 of the training sample | [data/review/round1/](../data/review/round1/SAMPLE-40.md) |
| 2026-12-18 | "Training has finished successfully using --max-dev-fpr 0.15" | CONTRIBUTIONS |
| 2026-12-18 | "I have completed my personal controlled-failure and reviewed recovery demonstration in the dashboard." | [demo evidence](../runs/demo/controlled-failure-20261218/EVIDENCE.md) |
| 2026-12-18 | P-01: "Yes, subject to verification of my actual demonstration." P-03: "Yes. The model made a negation error before deterministic correction." | [PREDICTIONS.md](../PREDICTIONS.md) |

## 7.3 What this evidence cannot show

- **Real speech:** that the checker works on real people's words. Every sentence here was written
  by Claude, in separate sessions.
- **Understanding:** that a reviewer understood what they approved, or who they were.
- **Robustness:** a 40-row pass says little about rare wording. The development probes suggest
  template shortcuts, and the held-out set is too small to rule them out.
- **Independent checking:** the development assistant wrote the evaluation code and the
  generation prompt. The independence of the held-out set covers its sentences, not its
  specification.
