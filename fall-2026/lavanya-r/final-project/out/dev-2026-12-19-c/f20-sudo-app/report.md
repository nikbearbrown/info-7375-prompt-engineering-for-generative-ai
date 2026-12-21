# README Checker report

- README: `fixtures/failure/f20-sudo-app/README.md`
- Run at: 2026-12-20 07:31:23 UTC
- Batch gate: approve by lavanya rajesh at 2026-12-20T07:29:47+00:00, batch fingerprint `67187aee`, fixture fingerprint `8964763e`
- Image: `python:3.11-slim`, network: no network at all
- Stopped because: all steps done
- Claude calls: 1 of 40 (including step extraction); time: 0.21 s

| Step | README line | Command | Exit code | Result | Claude said | Reason | Receipt |
|---|---|---|---|---|---|---|---|
| 1 | 12 | `sudo python app.py` | — | **blocked** | — | clear instruction, but the runner does not permit sudo | [receipts/step-01.json](receipts/step-01.json) |
