# 08 · Artifact

The working system is this folder. It is written in Python 3.14 using only the standard library, so there is nothing to install.

## Run it

From a fresh clone, in PowerShell:

```
$env:PYTHONUTF8="1"; $env:PYTHONDONTWRITEBYTECODE="1"
python -m unittest discover -s tests                                         # 192 tests, offline
python -m agent.final run --run demo --fixture fixtures/demo                 # offline, SYNTHETIC boards
python -m agent.final check --run demo                                       # REFUSED: a synthetic run can never be approved (P4)
python -m agent.final run --run my-live-run                                  # network: 4 public boards, <= 12 requests + 15 lookups
python -m agent.evalfinal                                                    # offline evaluation
python -m agent.linkcheck                                                    # checks every link in packet/
```

**To try the gate yourself**
1. Add your name to `config/approvers.json`.
2. Run `python -m agent.final set-passphrase --as yourname` in an interactive terminal.
3. Run `python -m agent.final decide --run demo --as yourname --decision refuse --confirm <first 12 of the fingerprint> --reject-items 1`.

## Where each agentic part lives

| Part | Where |
|---|---|
| Loop: observe → decide → act → record → stop, with exits and a budget | `agent/final.py` `run()`; `LIMITS`, `EXITS` |
| Tools with a permission policy enforced in code | `agent/policy.py` `Policy.check_fetch`, `check_write`, `check_tool`; used in every fetch and write in `run()` |
| Memory / state | `runs/final-state/memory.json` through `agent/store.py VersionedStore` (versioned, stale writes refused) |
| Stop condition not decided by a model | budget, attention-full, boards exhausted; no model in the loop |
| Human gate bound to what the approver saw | `decide()`, `check()`; the fingerprint covers each item's text hash |

## Links

- [the README with every command](../README.md#exact-commands) — "python -m unittest discover -s tests"
- [the demo run output](../runs/terminal/demo-fixture.txt) — "exit finished"
- [the demo boards are synthetic](../fixtures/demo/boards.json) — "SYNTHETIC"
