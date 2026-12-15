# README Checker report

- README: `fixtures/smoke/README.md`
- Run at: 2026-12-15 22:38:07 UTC
- Gate: approve by lavanya at 2026-12-15T22:37:47+00:00, fingerprint `c086d333`
- Image: `python:3.11-slim`, network: `none`
- Stopped because: all steps done
- Claude calls: 2 of 40 (including step extraction); time: 5.06 s

| Step | README line | Command | Exit code | Result | Claude said | Reason | Receipt |
|---|---|---|---|---|---|---|---|
| 1 | 8 | `python --version` | 0 | **pass** | — | exit code 0, promised output present or none promised, no warning signal | [receipts/step-01.json](receipts/step-01.json) |
| 2 | 9 | `python -c "print('dependencies ok')"` | 0 | **pass** | — | exit code 0, promised output present or none promised, no warning signal | [receipts/step-02.json](receipts/step-02.json) |
| 3 | 10 | `python app.py --config config/config.json` | 1 | **fail** | fail | documentation defect confirmed by a quote found in the receipt | [receipts/step-03.json](receipts/step-03.json) |
