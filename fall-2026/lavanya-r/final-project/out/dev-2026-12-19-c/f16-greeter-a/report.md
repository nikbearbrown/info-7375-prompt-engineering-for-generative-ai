# README Checker report

- README: `fixtures/failure/f16-greeter-a/README.md`
- Run at: 2026-12-20 07:31:20 UTC
- Batch gate: approve by lavanya rajesh at 2026-12-20T07:29:47+00:00, batch fingerprint `67187aee`, fixture fingerprint `006f9cc3`
- Image: `python:3.11-slim`, network: internal network with the local package index switched off (simulated outage); no internet
- Stopped because: no remaining step can run (all depend on a failed or blocked step)
- Claude calls: 2 of 40 (including step extraction); time: 12.17 s

| Step | README line | Command | Exit code | Result | Claude said | Reason | Receipt |
|---|---|---|---|---|---|---|---|
| 1 | 13 | `pip install greetlib` | 1 | **blocked** | blocked | Claude judged the cause outside the README or uncertain | [receipts/step-01.json](receipts/step-01.json) |
| 2 | 14 | `python app.py` | not run | **not run** | — | stopped by step 1 | [receipts/step-02.json](receipts/step-02.json) |
