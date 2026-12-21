"""Version 2, evidence for Ethan's cleaning decision: how many rows each candidate cleaning rule would remove.

Development months only (yellow and green September 2026, data/raw/), counted after version 1's three cleaning rules
(no missing value in the five columns; fare_amount >= 0; drop-off >= pick-up), in the whole month and in the
10,000-row development sample. No held-out month is opened. The candidates are options, not decisions.

    .venv/bin/python cleaning_evidence.py results/2026-12-18-v2-cleaning-evidence
"""
import hashlib
import json
import sys
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
TABLES = {
    "yellow": {"raw": "data/raw/yellow_tripdata_2026-09.parquet", "sample": "data/clean.parquet",
               "pickup": "tpep_pickup_datetime", "dropoff": "tpep_dropoff_datetime"},
    "green": {"raw": "data/raw/green_tripdata_2026-09.parquet", "sample": "data/green/clean.parquet",
              "pickup": "lpep_pickup_datetime", "dropoff": "lpep_dropoff_datetime"},
}
V1_RULES = "no missing value in the five columns; fare_amount >= 0; drop-off >= pick-up"


def _sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def candidates(df, pickup, dropoff):
    """{candidate: boolean Series of the rows it would remove}."""
    dur = (df[dropoff] - df[pickup]).dt.total_seconds() / 60
    mph = df.trip_distance / (dur / 60)
    month = df[pickup].dt.to_period("M").mode()[0]
    return {
        "exact duplicate rows (copies after the first)": df.duplicated(),
        "pickup outside the file's month": df[pickup].dt.to_period("M") != month,
        "duration 0 (drop-off = pick-up)": dur == 0,
        "distance > 0 but duration 0": (dur == 0) & (df.trip_distance > 0),
        "duration under 1 minute": dur < 1,
        "duration over 3 hours": dur > 180,
        "duration over 24 hours": dur > 1440,
        "trip_distance 0": df.trip_distance == 0,
        "trip_distance over 50 miles": df.trip_distance > 50,
        "trip_distance over 100 miles": df.trip_distance > 100,
        "trip_distance over 200 miles": df.trip_distance > 200,
        "speed over 60 mph (duration > 0)": (dur > 0) & (mph > 60),
        "speed over 100 mph (duration > 0)": (dur > 0) & (mph > 100),
        "fare_amount 0": df.fare_amount == 0,
        "fare_amount over 500": df.fare_amount > 500,
        "fare_amount over 1,000": df.fare_amount > 1000,
        "passenger_count 0": df.passenger_count == 0,
        "passenger_count over 6": df.passenger_count > 6,
    }


def table(t):
    cols = [t["pickup"], t["dropoff"], "passenger_count", "trip_distance", "fare_amount"]
    raw = pd.read_parquet(HERE / t["raw"], columns=cols)
    month = raw.dropna()
    month = month[(month.fare_amount >= 0) & (month[t["dropoff"]] >= month[t["pickup"]])]
    sample = pd.read_parquet(HERE / t["sample"])
    cm, cs = candidates(month, t["pickup"], t["dropoff"]), candidates(sample, t["pickup"], t["dropoff"])
    return {"raw_file": t["raw"], "raw_sha256": _sha(HERE / t["raw"]), "raw_rows": int(len(raw)),
            "rows_after_v1_rules": int(len(month)), "sample_file": t["sample"], "sample_sha256": _sha(HERE / t["sample"]),
            "sample_rows": int(len(sample)),
            "candidates": {k: {"month_rows": int(cm[k].sum()), "month_percent": round(100 * cm[k].mean(), 3),
                               "sample_rows": int(cs[k].sum())} for k in cm}}


def main(out_dir):
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    rec = {"what": "rows each candidate cleaning rule would remove, for Ethan's version 2 decision (options, not "
                   "decisions)", "counted_after": V1_RULES, "held_out_months_opened": "none",
           "tables": {name: table(t) for name, t in TABLES.items()}}
    (out / "counts.json").write_text(json.dumps(rec, indent=1) + "\n")
    for name, t in rec["tables"].items():
        print(f"{name}: {t['raw_rows']:,} raw rows, {t['rows_after_v1_rules']:,} after version 1's rules, "
              f"sample {t['sample_rows']:,}")
        for k, v in t["candidates"].items():
            print(f"  {k:48} month {v['month_rows']:>7,} ({v['month_percent']}%)  sample {v['sample_rows']:>4,}")
    print(f"record: {out / 'counts.json'}")


if __name__ == "__main__":
    main(sys.argv[1])
