# Baseline report (run every code-block command, flag the first failure)

- README: `fixtures/heldout/h14-config-reader/README.md`

| Step | README line | Command | Exit code | Result |
|---|---|---|---|---|
| 1 | 14 | `cp config.example.json config.json` | 0 | **pass** |
| 2 | 20 | `python reader.py` | 0 | **pass** |
