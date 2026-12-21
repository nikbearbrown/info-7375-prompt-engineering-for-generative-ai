# Baseline report (run every code-block command, flag the first failure)

- README: `fixtures/failure/f17-greeter-b/README.md`

| Step | README line | Command | Exit code | Result |
|---|---|---|---|---|
| 1 | 12 | `cp config/greeter.example.json config/greeter.json` | 0 | **pass** |
| 2 | 13 | `python app.py --config configs/greeter.json` | 1 | **fail** |
