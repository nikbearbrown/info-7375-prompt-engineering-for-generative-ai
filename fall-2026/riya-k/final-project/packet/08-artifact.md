# 08 · Artifact

The working system is this folder. How to run it from a fresh clone: [README.md](../README.md) ("Run it").

| Part | File |
|---|---|
| SQL tool + permission policy | `gtsql/policy.py` |
| Model interface, call budget, no-tools probe, reply parser | `gtsql/model.py` |
| The loop + the agent's own check | `gtsql/agent.py` |
| Results comparator + cause labels | `gtsql/compare.py` |
| Harness + report card | `gtsql/harness.py` |
| Human gate | `gtsql/gate.py`, `gtsql/review.py` |
| CLI | `gtsql/cli.py` |
| Independent check (no shared code) | `eval/recompute.py`, `tools/independent_check.py` |
| Tests + wrong versions | `tests/test_contract.py`, `tools/check_wrong_versions.py` |
| Controlled failure | `tools/stage_failure.py`, `tools/seeded_policy.py`, `controlled-failure/` |

Back: [07-evidence.md](07-evidence.md) · Next: [09-audit-note.md](09-audit-note.md)
