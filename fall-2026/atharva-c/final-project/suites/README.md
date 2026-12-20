# Person-written baseline suites

The October film promised a comparison of the generated suite against **a suite I wrote myself**, fault by fault. Put that suite here as `suites/atharva.json`. Write it **without** looking at the held-out faults (H01–H08) or at `out/*/eval*/`, and commit it before you run the comparison.

Format: a JSON list of test specs (the types and fields are in [CONTRACT.md](../CONTRACT.md#test-specs-sfspecpy)), for example:

```json
[
  {"id": "fare_not_null", "type": "not_null", "column": "fare_amount", "rationale": "why I think this matters"},
  {"id": "zone_ids", "type": "range", "column": "PULocationID", "min": 1, "max": 265, "rationale": "TLC zone table"}
]
```

Then:

```bash
python -m sf.evaluate out/run-20261214-heuristic-v2 --seeds 10 --baseline suites/atharva.json
```

The report adds a "baseline caught" column and the pitch target "no worse than the person-written suite".

*Status: `suites/atharva.json`, 8 tests, written by Atharva and committed in `2aeb77b` before the comparison. On held-out data it caught 4/8 faults with 0 false alarms; the generated v2 suite caught 1/8 (`c041d3c`). The baseline was scored on seed 0 only.*
