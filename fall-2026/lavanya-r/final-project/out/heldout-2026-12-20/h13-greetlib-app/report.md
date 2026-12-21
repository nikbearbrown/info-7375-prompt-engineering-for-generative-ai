# README Checker report

- README: `fixtures/heldout/h13-greetlib-app/README.md`
- Run at: 2026-12-20 07:31:51 UTC
- Batch gate: approve by lavanya rajesh at 2026-12-20T07:30:15+00:00, batch fingerprint `0d736e53`, fixture fingerprint `1c8da8fb`
- Image: `python:3.11-slim`, network: internal network with only the local package index (pypi.local); no internet
- Stopped because: all steps done
- Claude calls: 1 of 40 (including step extraction); time: 1.74 s

| Step | README line | Command | Exit code | Result | Claude said | Reason | Receipt |
|---|---|---|---|---|---|---|---|
| 1 | 13 | `pip install greetlib` | 0 | **warning** | — | succeeded, but the output contains a warning signal | [receipts/step-01.json](receipts/step-01.json) |
| 2 | 14 | `python app.py` | 0 | **pass** | — | exit code 0, promised output present or none promised, no warning signal | [receipts/step-02.json](receipts/step-02.json) |
