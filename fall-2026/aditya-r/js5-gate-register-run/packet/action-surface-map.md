# Action-surface map: what JS5 can do, and what it is allowed to do

*Packet document 3 of 10. Its job: separate **capability** (what the code can physically do) from **authority** (who may make it happen), and flag every external or irreversible effect.*
- **Bounded by:** the [data boundary](data-boundary.md).
- **Invoked by:** the [plan](plan.md).
- **Gated by:** [gates](gates.md).

| # | Surface | Capability (in code) | Authority (who may cause it) | External / irreversible? | Evidence |
|---|---|---|---|---|---|
| 1 | **read** the scoped captures, configuration, persona, eval set | `js5/inputs.py` reads only the files named in `config/scope.json`, and checks each capture's sha256 | anyone running a command | no | `inputs.read_capture`, G3 |
| 2 | **read** posting text as instructions | **none**. Text is data; decisions come only from files in `decisions/`. | — | — | `test_injected_approval_text_is_not_included` |
| 3 | **propose**: write `out/runs/<name>/` (proposal, view, screen rows, check) | `js5 run` | anyone running a command | no: local files, regenerable | the README commands |
| 4 | **write** eval rows `eval/results/`, failure evidence `evidence/controlled_failure/formal/` | `js5 eval`, `js5 failure` | anyone running a command | no: local, regenerable | — |
| 5 | **decide** (approve / refuse / defer / escalate / revoke) | a JSON file in `decisions/`. The code only **reads** decisions. | **Aditya Raj only** (`config/reviewers.json`). Claude Code only as a labeled verbatim transcription of his message. | no | G1, G2; `test_unauthorized_reviewers` |
| 6 | **write after approval**: `out/approved/<fingerprint>.json` | `gate.apply`, create-only. It refuses unless the status is `APPROVED` **from the production gate, by a human reviewer**: a synthetic or test-registry approval can never create the file (fixed after review RF1). | a matching, unexpired, checked decision by Aditya | no: a local file, deletable. It records his decision; nothing outside reads it. | `test_apply_is_create_only_and_only_after_approval` |
| 7 | **pause** | `PAUSED` file → every command refuses (exit 5); G0 | Aditya (anyone with write access to his folder) | no | `test_cli_refuses_while_paused` |
| 8 | **send**: email, message, apply, submit a form | **none** | nobody, through this agent | would be external and irreversible, so it is not built | `test_js5_imports_no_network_module` |
| 9 | **log in** | **none**; no credentials in the folder | nobody | — | same |
| 10 | **publish**: post the folder to GitHub, upload to Canvas | **none in JS5.** `git push` and the Canvas upload are Aditya's own acts. | Aditya | **external, and in practice irreversible** (git history in a shared repo) | REGISTER D11 |
| 11 | **network**: fetch anything | **No JS5 code path makes a request**, but the capability is not absent (corrected after review RF4). JS5's own modules import no network module. The inherited JS1 `inherited/board.py`, imported for its parsers, imports `urllib.request` and defines `fetch()`, which no JS5 code calls. A full run and the eval run passed with `socket.connect`, `socket.create_connection` and `inherited.board.fetch` disabled; `js5 failure` was not run under that test. The JS4 captures were made earlier, under JS4's allow-list. | nobody (in JS5) | — | `test_js5_imports_no_network_module`, `test_full_run_and_eval_with_network_disabled` |

## Capability that is not authority

- **The posting URLs are in the proposal.** They are text: nothing in JS5 can follow them. A person could. That is outside the agent, and the approval says it does not permit applying.
- **`out/approved/` is writable by any process on the machine.** The gate controls the agent's write, not the filesystem. A hand-written file there is not an approval: the gate never reads `out/approved/`.
- **The planted reader exists in the code** (`js5/planted.py`) so that the failure can be reproduced. It runs only with `--plant`, and its proposals can never pass G7.

## The session that built this (not the agent)

Claude Code's session did use the network:
- to talk to the model;
- to run `git clone` / `git fetch` of the course repo;
- once, through a web-fetch agent, to read the two providers' API documentation ([REGISTER §1](../REGISTER.md#endpoint-terms)).

None of that is a capability of the JS5 agent.
