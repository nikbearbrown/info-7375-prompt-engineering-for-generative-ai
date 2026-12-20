# 3. Action-surface map

prev: [data boundary](data-boundary.md) · next: [plan](plan.md)

Everything the system can read, write or send, the authority each needs, and where it is enforced.
The policy file is [config/policy.json](../config/policy.json); the enforcement is `optc/policy.py`
(`check()` runs before every tool), tested in `tests/test_contract.py::TestPolicy`.

| surface | effect | tool | authority needed | enforced by |
|---|---|---|---|---|
| Greenhouse job API: one posting | read (network) | `fetch_posting` | none (public); HTTPS GET to `boards-api.greenhouse.io` only | policy host + method + scheme check |
| posting's own public page (v1.2) | read (network) | `check_page` | none (public); GET to the 8 listed hosts only; every redirect hop re-checked | policy host check + `_PolicyRedirects` |
| Greenhouse job API: board list | read (network) | `list_board` (collection script only) | same | same |
| H-1B extract | read (file) | `lookup_sponsor` | file under `data/` | policy path check |
| config, eval, out | read (file) | `read_json` | file under `config/`, `data/`, `eval/`, `out/` | policy path check |
| run records, memory, proposals | write (file) | `write_text` | path under `out/` | policy path check (resolves `..`) |
| shortlist | write (file) | `export_shortlist` | an approval record that verifies again (C6) | `gate.export` → `gate.verify` (E1) |
| gate decision record | write (file) | `gate decide` | a listed approver, shown the exact report (A1–A7) | `optc/gate.py` |
| Claude (audit reviewer only) | send text | `scripts/review_packet.py` | my committed predictions; no tools given to Claude | script refuses otherwise; `--disallowedTools`, `--strict-mcp-config` |

## Never (no tool exists, and the policy refuses the call)

Submit an application · send email, messages or connection requests · log in or store a credential ·
any HTTP method but GET · any host not listed for that tool in `config/policy.json` (the API host, plus 8 posting-page hosts for `check_page`) · write outside `out/` · edit `config/` ·
call a model at run time. Deliberate failure cases F10–F12 attempt three of these
([evidence §3](evidence.md#3-deliberate-failure-cases)).

## What the policy cannot stop

The policy guards the agent's own tools. It cannot stop **me**: a person running a different script,
editing `config/`, or using the shortlist to apply. Applying stays a human act outside the system.
`scripts/collect.py` and `scripts/resnapshot.py` use the same tools, so they go through the same policy.
