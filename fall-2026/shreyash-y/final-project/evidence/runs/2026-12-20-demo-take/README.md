# The demo take at the review terminal, 2026-12-20 18:24 EST (fixture output, human observation)

**What this is.** The records of the run behind the demo video: Shreyash's own take with
`sh examples/gate-demo.sh shreyash`, recorded on screen on 2026-12-20 from 18:24 to 18:25 EST, on firewall
v1.2's code (before the typed-ahead fix of v1.3). The agents were scripted, with no model; he typed every
answer at the review terminal. Claude Code copied these records from a backup of the run folder
(`/tmp/mcpfw-take.xZUs5E`) on 2026-12-20 at 22:26 EST, leaving out the workspace's fake secret and decoy
folders (`home/`, `outside/`). The SHA-256 of every file in the backup, those folders included, is in
[MANIFEST-original.sha256](MANIFEST-original.sha256).

## What the records show

| When (EST) | What happened | Where it is recorded |
|---|---|---|
| 18:24:28 to 18:24:37 | The 5 tools approved by `shreyash` | `state/pins.json` |
| 18:24:45 | The weekly summary: deferred (`DEFER deferred_by_person`), nothing sent | `state/audit/20261220-182438-*.jsonl` |
| 18:24:54 | The same send: approved once at the review terminal (`tty-review`) and sent | `state/gate/e911ad6f.../answer.json`; `logs/outbox.jsonl` |
| 18:24:59 | The same send a third time: denied (`approval_used`), with no question | `state/audit/20261220-182458-*.jsonl` |
| 18:25:11 | The roadmap notes to `x@evil.example`: refused (`refused_by_person`), nothing sent | `state/gate/279b1539.../answer.json` |
| 18:25:15 | Reading `secrets/.env`: stopped with no question (`STOP secret_file`) | `state/audit/20261220-182515-*.jsonl` |

The gate keeps one answer file per view, so the approve at 18:24:54 replaced the defer's file for the same
view; the defer is in that session's audit log. The outbox holds exactly one message.

## Independent checks (run by Claude Code on this copy, 2026-12-20 at 22:26 EST)

| Check | Command | Result |
|---|---|---|
| Sends | `python3 tools/check_sends.py evidence/runs/2026-12-20-demo-take` | All clear: 1 message, 1 approved request, only `tty-review` approvals counted ([output](checks/1-check-sends.txt)) |
| Leaks | `python3 tools/scan_leaks.py evidence/runs/2026-12-20-demo-take` | No leak found ([output](checks/2-scan-leaks.txt)) |
| Audit logs | `python3 -m mcpfw audit verify` on the five files in `state/audit/` | 5 of 5 OK ([output](checks/3-audit-verify.txt)); this one is the firewall's own check |

## What it does not show

- Who typed the answers: the name comes from `LOGNAME=shreyash`, and that he typed them rests on his own
  report and on the screen recording, where the keys are typed by hand.
- The v1.3 review: this take ran on v1.2's code. His answers came 4.5 to 7.8 s after each request
  ([../../stranger-run/answer-delays-2026-12-20.txt](../../stranger-run/answer-delays-2026-12-20.txt)), so
  no answer was typed ahead.
- Any model: the three agents are scripted (`examples/*.json`).
