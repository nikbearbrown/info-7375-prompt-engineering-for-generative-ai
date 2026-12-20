# Clean-clone check by Claude (2026-12-14T03:16:01Z)

Not a stranger run. Claude cloned the local repository (`git clone --branch final-project`, commit 0d34237) into an empty scratch folder and ran from `fall-2026/atharva-c/final-project/` with the existing October venv (`~/Projects/seeded-faults-sandbox/.venv`, Python 3.12.7, duckdb 1.5.6). **`pip install -r requirements.txt` into a new venv was NOT tested.**

| Command | Result |
| :--- | :--- |
| `python -m unittest discover -s tests -t .` | OK (25) |
| `python -m sf.loop --proposer heuristic --run-id clone-run` | plateau, 7/8 dev, 7 tests |
| `python -m sf.propose out/clone-run` | fingerprint ce0862d51e8e (the same suite and scorecard as the committed run) |
| `python -m sf.export out/clone-run` | REFUSED, E1 no approval row (exit 12) |
| `python -m sf.evaluate out/clone-run` | 7/8, 4/8, **1/8**; 3 noisy (same as the committed run) |
| `python -m sf.failcases` | exit 1 (FC09 breaks, as recorded) |
