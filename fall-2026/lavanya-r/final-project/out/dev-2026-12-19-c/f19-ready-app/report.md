# README Checker report

- README: `fixtures/failure/f19-ready-app/README.md`
- Run at: 2026-12-20 07:31:23 UTC
- Batch gate: approve by lavanya rajesh at 2026-12-20T07:29:47+00:00, batch fingerprint `67187aee`, fixture fingerprint `bb9b6fc9`
- Image: `python:3.11-slim`, network: no network at all
- Stopped because: all steps done
- Claude calls: 1 of 40 (including step extraction); time: 0.27 s

| Step | README line | Command | Exit code | Result | Claude said | Reason | Receipt |
|---|---|---|---|---|---|---|---|
| 1 | 12 | `python server.py` | 0 | **fail** | — | the README promises output that did not appear | [receipts/step-01.json](receipts/step-01.json) |
