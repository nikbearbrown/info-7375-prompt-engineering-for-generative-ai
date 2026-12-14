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

*Status: no baseline suite yet (TODO-ATHARVA).*
