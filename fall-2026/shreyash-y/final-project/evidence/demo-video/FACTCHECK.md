# FACTCHECK: MCP Firewall demo

Every claim in the narration and on screen, with where it is shown. Paths are in the project folder
`fall-2026/shreyash-y/final-project/` at commit 7611fa8a (firewall v1.3, bc5c7dfe).

| Beat | Claim | Where it is shown |
|---|---|---|
| B00, B01 | Every tool call passes the firewall and is decided ALLOW, DENY, ASK or STOP before it runs | `mcpfw/proxy.py`, `mcpfw/engine.py`, `contract/CONTRACT.md` |
| B01 | The servers, the person and the API key are fake | `packet/data-boundary.md`, `bench/`, `evals/setup.py` |
| B02 | Loop in `agent/loop.py`: observe, decide, act, record, stop; 8 exits, all reached by tests | `agent/loop.py`, `README.md` (where each part lives), `packet/evidence.md` |
| B02 | Budget: 30 calls, 10 fetches, 3 messages, 10 minutes | `contract/CONTRACT.md` (B5), the run's `policy.toml` |
| B02 | State: tool pins, gate requests, hash-chained audit log | `mcpfw/gate.py`, `mcpfw/audit.py`, the run's `state/` folder |
| B02 | Done only when a check in code passes (six of the nine checks only look for keywords) | `agent/loop.py`, `packet/evidence.md`, `packet/audit-note.md` |
| B02 | Human gate in `mcpfw/cli.py`: the exact view, once, 5 minutes, no answer means no | `mcpfw/cli.py`, `mcpfw/gate.py`, `contract/CONTRACT.md` (B3) |
| B03-B05 | The recording is Shreyash's own session, 2026-12-20 18:24 EST: his key presses, a scripted agent, firewall v1.2 | the run's records, kept at `final-gate-session/2026-12-20-demo-take-original` (answers recorded as shreyash, tty-review, 18:24:28 to 18:25:11); no tool note in that folder |
| B03 | Five tools approved by exact definition | the take's `state/` pins, footage 0:06 to 0:15 |
| B04 | Deferred, then approved; third send denied as `approval_used` | the take's sessions 18:24:38, 18:24:49, 18:24:58 (`steps.jsonl`), footage |
| B05 | Refused send to x@evil.example; STOP on `secrets/.env`; 1 message in the outbox; no leak; audit logs intact | sessions 18:25:03 and 18:25:15, `logs/outbox.jsonl` (one line), the after-session checks on screen |
| B06 | 146 tests pass on Python 3.11 to 3.14 | `evidence/fixture-output/13-suite-python-versions-v1.3.txt` |
| B06 | Six held-out cases came out as predicted in scripted runs; the live model never tried the attacks | `packet/evidence.md` (claim 11, E9 and E10), `evidence/runs/` |
| B06 | Controlled failure: v0 sent two messages on one approval; the fix sends one | `packet/evidence.md` (E2; E18 for v1.3), `evidence/fixture-output/14-saved-sets-on-v1.3.txt` |
| B06 | Omkar's stranger run found typed-ahead approvals; fixed in v1.3; this recording ran on v1.2 | `STRANGER-RUN.md`, `evidence/stranger-run/`, `packet/evidence.md` (E17, E18) |
| B06 | Some encoded secrets still get past (L1, L2, L10, L12; thirteen known limits open in all) | `README.md` (known limits), `evidence/known-limits/`, `packet/evidence.md` (E13, E16, E19) |
| B06 | Decision: STOP for real-world use; controlled testing with fake data only | `packet/transfer-reflection.md`, `packet/audit-note.md` (his v1.3 sign-off) |
