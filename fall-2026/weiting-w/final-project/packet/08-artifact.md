# 08 — Artifact

The working system is this folder. Exact commands are in [`README.md`](../README.md).

| part | file |
|---|---|
| command line | [`stringwatch/cli.py`](../stringwatch/cli.py) |
| loop, budget, tools | [`stringwatch/loop.py`](../stringwatch/loop.py) |
| who picks the next step (rule or Claude) | [`stringwatch/driver.py`](../stringwatch/driver.py) |
| permission policy | [`stringwatch/policy.py`](../stringwatch/policy.py) |
| index of defined names | [`stringwatch/index.py`](../stringwatch/index.py) |
| C# reference scanner | [`stringwatch/scan.py`](../stringwatch/scan.py) |
| rule suggester and verifier | [`stringwatch/suggest.py`](../stringwatch/suggest.py) |
| Claude suggester | [`stringwatch/claude.py`](../stringwatch/claude.py) |
| gates G1, G2 | [`stringwatch/gate.py`](../stringwatch/gate.py) |
| report and review | [`stringwatch/report.py`](../stringwatch/report.py) |
| tests | [`tests/`](../tests/) |
| evaluation | [`eval/run_eval.py`](../eval/run_eval.py), cases in [`eval/cases/`](../eval/cases/) |
| fixtures | [`fixtures/base_project/`](../fixtures/base_project/), [`fixtures/demo_project/`](../fixtures/demo_project/) |

Toolchain: Python 3.10 or newer, standard library only. `pytest` for the tests.
`claude` mode also needs `ANTHROPIC_API_KEY`.

## Links out of this document

- `../README.md` -- contains `python3 -m stringwatch check fixtures/demo_project --out out`
