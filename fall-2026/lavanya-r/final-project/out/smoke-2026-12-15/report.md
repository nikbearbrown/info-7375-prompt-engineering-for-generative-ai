# README Checker report

- README: `fixtures/smoke/README.md`
- Run at: 2026-12-15 21:58:10 UTC
- Image: `python:3.11-slim`, network: none
- Mode: code blocks only, no Claude judgment (agent loop not built yet)

| Step | README line | Command | Exit code | Result | Reason | Receipt |
|---|---|---|---|---|---|---|
| 1 | 8 | `python --version` | 0 | **pass** | exit code 0, promised output present or none promised, no warning signal | [receipts/step-01.json](receipts/step-01.json) |
| 2 | 9 | `python -c "print('dependencies ok')"` | 0 | **pass** | exit code 0, promised output present or none promised, no warning signal | [receipts/step-02.json](receipts/step-02.json) |
| 3 | 10 | `python app.py --config config/config.json` | 1 | **blocked** | command failed and no valid Claude judgment is available; cause uncertain | [receipts/step-03.json](receipts/step-03.json) |
