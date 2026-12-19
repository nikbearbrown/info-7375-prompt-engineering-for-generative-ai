# 03 — Action-surface map

Every action, and what authority it needs. Each row is enforced by
[`stringwatch/policy.py`](../stringwatch/policy.py) and tested in
[`tests/test_policy.py`](../tests/test_policy.py).

| action | tool | where | authority needed |
|---|---|---|---|
| read | `list_files`, `read_file`, `build_index` | `Assets/**` with suffix `.cs .controller .shader .inputactions`, and `ProjectSettings/TagManager.asset` | the user pointing the tool at the project |
| read anything else | — | `.meta`, other settings, anything outside the project | **refused** |
| write | `write_report`, gate records | only `report.json`, `report.md`, `trace.jsonl`, `g1-request.json`, `g2-request.json`, `gate-g1.json`, `gate-g2.json`, inside `--out` | the user choosing `--out` |
| write inside the Unity project | — | anywhere under the project | **refused**, and `--out` inside the project is refused at start |
| send | `suggest_model` | `POST https://api.anthropic.com/v1/messages`, port 443 | G1 approved for those exact items |
| send (driver) | `--driver claude` choosing a step | same host; paths and counts only | the user passing `--driver claude` |
| choose a step not on the legal list, or stop early | — | — | **refused** and recorded; 3 in a row end the run |
| send anywhere else | — | any other host, method, scheme or port | **refused** |
| mark report reviewed | `review` | `report.md` header | G2 approved for that exact list of findings |

There is no delete, no rename, no shell command, and no network call in `rule` mode.

## Links out of this document

- `../stringwatch/policy.py` -- contains `write inside the Unity project refused`
- `../tests/test_policy.py` -- contains `def test_refuses_the_model_call_without_g1`
