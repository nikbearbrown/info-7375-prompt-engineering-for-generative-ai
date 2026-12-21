# FREEZE — `freeze-1-2026-12-18`

**Declared 2026-12-18 by Ashwin, before the held-out split was run.**

> I authorize running the seven held-out scenarios after that freeze. Preserve every outcome,
> including failures, without tuning against held-out results or selectively rerunning poor
> results. Keep development and held-out results separate.

Verify at any time:

```bash
python3 scripts/verify_freeze.py
```

Exit 0 means every frozen file hashes to what it did here. Exit 1 lists what moved.

---

## Fingerprint

```
6984cef2b30ebb357fb051cf286522c389c94e36008dc7765bf0eccba324ec8d
```

sha256 over each path and the sha256 of its contents, in the order below. It is computed from
the files, not from this document, so it cannot be kept accurate by remembering to update a
page. Every harness report carries it; two reports with different fingerprints were not
produced by the same system and their numbers are not comparable.

## What is frozen — 19 files

| file | sha256 (first 16) |
|---|---|
| `eval/RUBRIC.md` | `3af44185746a2f86` |
| `eval/harness.py` | `feba6180c6052cb4` |
| `eval/baseline.py` | `571d1b5fa877ae2e` |
| `eval/RUN-POLICY.md` | `19f85eadab7e5ff5` |
| `eval/SELECTION-RULE.md` | `7aaea43a114a3300` |
| `agent/loop.py` | `8377eacf9adea3bd` |
| `agent/model.py` | `2a3765cbc01f08c7` |
| `agent/context.py` | `7f264075c6fa0db4` |
| `agent/checker.py` | `59a930a238857850` |
| `agent/gate.py` | `add564e26ac81080` |
| `agent/fingerprint.py` | `06e3651ee4ee33c0` |
| `agent/canon.py` | `c0c74cb4ab69c4b6` |
| `agent/policy.py` | `62977d7769abf8d5` |
| `agent/__main__.py` | `12930201c69f1f41` |
| `agent/tools/__init__.py` | `63f4d2d74818f350` |
| `agent/tools/read_logs.py` | `73478ba963399949` |
| `agent/tools/query_traces.py` | `2ff2d39c156fdc2e` |
| `agent/tools/read_deploys.py` | `3058646e2281b14b` |
| `contracts/CONTRACT.md` | `cc3488e297d2f64c` |

Grouped by what the freeze was asked to cover:

- **The prompts** — `agent/loop.py`, which holds `P-1`, `P-2` and the worked example in both.
- **Model configuration** — `agent/model.py` (adapters, `num_ctx` 8192, `num_predict` 1024,
  `temperature` 0.0, `seed` 0, the ollama deadline) and `agent/context.py` (the ceiling and the
  character budget).
- **Implementation** — `agent/checker.py` (number 1), `agent/gate.py`, `agent/fingerprint.py`,
  `agent/canon.py`, `agent/policy.py`, `agent/__main__.py` and the three read-only tools.
- **Selection rule** — `eval/SELECTION-RULE.md`, the MS-1 rule experiment B rests on.
- **Scoring rubric** — `eval/RUBRIC.md`, `rubric-v1`, itself frozen 2026-12-14 before any run.
- **Evaluation methodology** — `eval/harness.py`, `eval/baseline.py`, `eval/RUN-POLICY.md`.
- **The contract** — `contracts/CONTRACT.md`.

## What is not frozen, and why

- **`faults/catalogue.json` and the scenario bundles.** Inputs, not the system. The held-out
  scenarios and their true causes were written before any of this and have not been touched;
  freezing them here would imply they were in question.
- **Run records, label files and result JSON.** Outputs. Held-out runs are *appended* after this
  freeze — that is the authorised next step, and freezing the record of runs would make it
  impossible.
- **The console (`web/`, `api/`).** It reads results and cannot change one. A change there cannot
  move a number, and pretending otherwise would make the fingerprint noisy enough to ignore.
- **Documentation.** This file, the checklist and the write-ups describe the results. Freezing
  prose would mean a correction to a sentence invalidated a measurement.

## What the freeze commits to

1. **No tuning against held-out results.** Not the prompt, not the budgets, not the rubric, not
   the selection rule. If a held-out number is bad, it is reported as a bad number.
2. **No selective re-running.** A held-out run is run once. A poor result is not re-rolled, and a
   good one is not kept because it is good. A run that fails on infrastructure may be re-run only
   with the failure preserved and the reason recorded in the manifest.
3. **Development and held-out stay separate.** Separate report files, separate manifest entries,
   never combined into one figure.
4. **Everything is preserved, including failures.** `eval/RUN-POLICY.md` rule 4: every run folder
   on disk is either declared or explicitly excluded with a reason.

## State at the freeze

| | |
|---|---|
| development scenarios scored | 11 of 11 |
| claim-support labels | 24 of 24, by Ashwin, `rubric-v1` |
| diagnosis verdicts | 21 of 21, by Ashwin |
| `unscored` | 0 in every arm of both experiments |
| manifest entries | 55 declared, 7 excluded with reasons |
| default prompt version | `P-1` (D6, closed 2026-12-18) |
| held-out scenarios | 7, **not yet run at the moment of the freeze** |
| test suite | 962 on Python 3.12 and 3.15 |

## If this check ever fails

Do not re-stamp the file. `--write` exists to declare a *new* freeze, not to silence a warning
about the old one. A fingerprint that gets refreshed whenever it disagrees with the tree records
nothing at all. The two honest responses are to revert the change, or to declare a new freeze and
re-run everything that was measured under the previous one.
