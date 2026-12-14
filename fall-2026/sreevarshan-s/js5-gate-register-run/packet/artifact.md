# Artifact

*Claude's draft, 2026-12-07; PENDING the author's review.*

## What it is

The artifact is a standard-library Python 3.13 package, `js5/`, with pytest tests (`tests/`, 8.4.2). It has bundled inputs, a specification ([../APPROVAL.md](../APPROVAL.md)), a register ([../REGISTER.md](../REGISTER.md)) and committed outputs. It needs no third-party package at run time.

| Module | Role |
|---|---|
| `js5/bundle_inputs.py` | build, check and verify `inputs/` |
| `js5/evidence.py` | one evidence record per (board, id) |
| `js5/gate.py` | per-posting checks and the proposal ([gates](gates.md#automated-gate-per-posting)) |
| `js5/canonical.py`, `js5/check_fingerprint.py` | the fingerprint and its independent checker |
| `js5/approval.py` | rules 0–16 (16: production records fail closed) |
| `js5/approve.py` | the author's TTY approval CLI |
| `js5/supervised_run.py` | acts on a valid record; audit log |
| `js5/offline_run.py` | the real offline run |
| `js5/refresh_liveness.py` | live refresh, only on the author's yes |
| `js5/demo.py`, `js5/controlled_failure.py` | labelled demonstrations |
| `js5/evaluate.py`, `js5/eval_report.py`, `js5/check_skip_report.py` | the evaluation and its independent check |
| `js5/evidence_graph.py`, `js5/check_links.py` | the claim graph and the packet link check |
| `js5/make_zip.py` | the submission ZIP |

## How to run it

The exact commands are in [../README.md](../README.md). In short:

```bash
PYTHONDONTWRITEBYTECODE=1 python3 -m pytest -q -p no:cacheprovider
python3 -m js5.bundle_inputs --verify
python3 -m js5.offline_run
python3 -m js5.demo
python3 -m js5.controlled_failure --out /tmp/cf-replay
python3 -m js5.evidence_graph --check
python3 -m js5.check_links
```

## Rebuild from the ZIP

`python3 -m js5.make_zip OUT.zip` packs the files that git tracks. It leaves out `.git/`, caches, `approvals/*.json` (none exists) and anything the privacy scan flags.

To check the ZIP, extract it into an empty folder with no JS1–JS4 next to it and run the commands above. The tests that need `.git` skip there by design ([../TEST_RESULTS.md](../TEST_RESULTS.md)).

Outputs land in `output/`; the register lists each one ([data boundary](data-boundary.md)).
