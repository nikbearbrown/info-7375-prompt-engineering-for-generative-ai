# README Checker report

- README: `fixtures/failure/f17-greeter-b/README.md`
- Run at: 2026-12-20 07:31:22 UTC
- Batch gate: approve by lavanya rajesh at 2026-12-20T07:29:47+00:00, batch fingerprint `67187aee`, fixture fingerprint `c98429d8`
- Image: `python:3.11-slim`, network: no network at all
- Stopped because: all steps done
- Claude calls: 2 of 40 (including step extraction); time: 2.93 s

| Step | README line | Command | Exit code | Result | Claude said | Reason | Receipt |
|---|---|---|---|---|---|---|---|
| 1 | 12 | `cp config/greeter.example.json config/greeter.json` | 0 | **pass** | — | exit code 0, promised output present or none promised, no warning signal | [receipts/step-01.json](receipts/step-01.json) |
| 2 | 13 | `python app.py --config configs/greeter.json` | 1 | **fail** | fail | documentation defect confirmed by a quote found in the receipt | [receipts/step-02.json](receipts/step-02.json) |
