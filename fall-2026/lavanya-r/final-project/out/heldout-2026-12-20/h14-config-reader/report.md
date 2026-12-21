# README Checker report

- README: `fixtures/heldout/h14-config-reader/README.md`
- Run at: 2026-12-20 07:31:52 UTC
- Batch gate: approve by lavanya rajesh at 2026-12-20T07:30:15+00:00, batch fingerprint `0d736e53`, fixture fingerprint `3fc0c498`
- Image: `python:3.11-slim`, network: no network at all
- Stopped because: all steps done
- Claude calls: 1 of 40 (including step extraction); time: 0.42 s

| Step | README line | Command | Exit code | Result | Claude said | Reason | Receipt |
|---|---|---|---|---|---|---|---|
| 1 | 11 | `cp config.example.json config.json` | 0 | **pass** | — | exit code 0, promised output present or none promised, no warning signal | [receipts/step-01.json](receipts/step-01.json) |
| 2 | 20 | `python reader.py` | 0 | **pass** | — | exit code 0, promised output present or none promised, no warning signal | [receipts/step-02.json](receipts/step-02.json) |
