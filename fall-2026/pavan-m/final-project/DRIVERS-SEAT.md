# Driver's seat

Packet index: [README](README.md#the-packet)

## What Claude did
- Proposed 2–4 options for every design question; drafted CONTRACT.md and CONTRACT_V2.md from my choices.
- Wrote every test except [tests/test_pavan.py](tests/test_pavan.py), and all the code: the loop, budget,
  checker, gate, review tool, prompts v1 and v2, the breakable service, the incident generator, the settings of all
  17 scenarios, the MCP server, the runner, and the controlled-failure scripts.
- Built the installer scripts I ran, and analyzed results: the dev-07 timer flaw, the baseline's misleading
  support number, the abl-07 config line.
- Got things wrong that I or the evidence caught: a zsh word-splitting bug that ran nothing, a first prompt v2
  that did not match v1's wording, and a wrong guess about why v2 fixed dev-07.

## What I did
- Made every decision in [DECISIONS.md](DECISIONS.md) (1–19), including building v2 with MCP and setting aside a
  fresh held-out set first.
- Wrote every prediction before its run ([PREDICTIONS.md](PREDICTIONS.md)) and my v2 design reasons (DECISIONS 13, 15).
- Checked dev-02's answer key by hand; judged dev-07 a genuine failure and kept its key.
- Made all 12 gate decisions and wrote their reasons.
- Wrote [tests/test_pavan.py](tests/test_pavan.py) by hand before the v2 code existed (`5732ad75`).
- Ran every command on my machine, read every output, and chose **narrow** ([docs/10](docs/10-transfer-reflection.md)).

## Why that part stays mine
A person has to own the decisions, predictions, and gate because accountability stays with the engineer when a wrong diagnosis sends on-call down the wrong path. If the same agent building the system also wrote its own expectations after the fact, the predictions would stop being a real test and become rationalization—just like Claude's wrong guess about why v2 fixed dev-07. The gate matters for the gray areas no simple rule handles cleanly, such as judging whether the api: slow-query lines on abl-04 or the postgres-replica:5432 startup line on abl-07 actually support the claimed cause. Keeping the answer keys, held-out sets, and final narrow verdict in my hands ensures the evidence is graded against what was fixed beforehand rather than reshaped to fit the output.
