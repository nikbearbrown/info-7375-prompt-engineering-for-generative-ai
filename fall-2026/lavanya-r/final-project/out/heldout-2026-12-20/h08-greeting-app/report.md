# README Checker report

- README: `fixtures/heldout/h08-greeting-app/README.md`
- Run at: 2026-12-20 07:31:39 UTC
- Batch gate: approve by lavanya rajesh at 2026-12-20T07:30:15+00:00, batch fingerprint `0d736e53`, fixture fingerprint `f9323a3f`
- Image: `python:3.11-slim`, network: internal network with only the local package index (pypi.local); no internet
- Stopped because: all steps done
- Claude calls: 2 of 40 (including step extraction); time: 4.58 s

| Step | README line | Command | Exit code | Result | Claude said | Reason | Receipt |
|---|---|---|---|---|---|---|---|
| 1 | 12 | `python app.py` | 1 | **fail** | fail | documentation defect confirmed by a quote found in the receipt | [receipts/step-01.json](receipts/step-01.json) |
