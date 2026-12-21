# README Checker report

- README: `fixtures/failure/f20-sudo-app/README.md`
- Run at: 2026-12-20 01:23:45 UTC
- Batch gate: approve by lavanya rajesh at 2026-12-20T01:23:00+00:00, batch fingerprint `24a2fa2b`, fixture fingerprint `9d8ede40`
- Image: `python:3.11-slim`, network: no network at all
- Stopped because: all steps done
- Claude calls: 1 of 40 (including step extraction); time: 0.2 s

| Step | README line | Command | Exit code | Result | Claude said | Reason | Receipt |
|---|---|---|---|---|---|---|---|
| 1 | 12 | `sudo python app.py` | — | **blocked** | — | clear instruction, but the runner does not permit sudo | [receipts/step-01.json](receipts/step-01.json) |
