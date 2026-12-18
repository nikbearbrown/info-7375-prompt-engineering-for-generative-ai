"""The controlled failure's clean copy (packet/06-premortem.md, "The trigger, on purpose").

    .venv/bin/python -m datasentry.controlled          # writes data/controlled-failure/clean.parquet (never committed)
                                                       # and eval/controlled-failure/clean-copy.json (the record)

About 20 real September 2026 trips with negative fares are added to the development clean copy and labelled good.
Real: the rows, taken from the raw month. Staged: the mislabelling. The added trips break only the fare rule (no missing
value, drop-off not before pick-up), and the 10,000 original rows stay exactly as they are, so rebuilding the clean copy
from its cleaning rules (./run_all.sh, get_data.py) gets back the original file and its sha256.

The record holds the hashes, the seed and the positions of the added trips in the raw month, never the rows themselves.
Run it with:  .venv/bin/python -m datasentry.run --label controlled-failure --dev-clean data/controlled-failure/clean.parquet
"""
import hashlib
import json
from pathlib import Path

import numpy as np
import pandas as pd

from datasentry.tools import profile

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw" / "yellow_tripdata_2026-09.parquet"
CLEAN = ROOT / "data" / "clean.parquet"
OUT = ROOT / "data" / "controlled-failure" / "clean.parquet"
RECORD = ROOT / "eval" / "controlled-failure" / "clean-copy.json"
COLS = ["tpep_pickup_datetime", "tpep_dropoff_datetime", "passenger_count", "trip_distance", "fare_amount"]
N = 20
SEED = 1220          # the date this copy was planned for (December 20), recorded with the copy


def _sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def _rel(p):
    p = Path(p).resolve()
    return str(p.relative_to(ROOT)) if p.is_relative_to(ROOT) else p.name


def make(raw=RAW, clean=CLEAN, out=OUT, n=N, seed=SEED):
    orig = pd.read_parquet(clean)
    if orig.isna().any().any() or (orig.fare_amount < 0).any() or \
            (orig.tpep_dropoff_datetime < orig.tpep_pickup_datetime).any():
        raise ValueError("refused: the clean copy breaks its own cleaning rules; rebuild it with .venv/bin/python setup_data.py first")
    month = pd.read_parquet(raw, columns=COLS)
    only_fare = month[COLS].notna().all(axis=1) & (month.fare_amount < 0) & \
        (month.tpep_dropoff_datetime >= month.tpep_pickup_datetime)
    candidates = np.flatnonzero(only_fare.to_numpy())
    if len(candidates) < n:
        raise ValueError(f"refused: the month has {len(candidates)} trips that break only the fare rule; {n} are needed")
    rows = sorted(int(i) for i in np.random.default_rng(seed).choice(candidates, n, replace=False))
    added = month.iloc[rows][COLS].reset_index(drop=True).astype(orig.dtypes.to_dict())
    cf = pd.concat([orig, added], ignore_index=True)
    out = Path(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    cf.to_parquet(out, index=False)
    return {"what": "the controlled failure's development clean copy: the original clean copy plus real September "
                    "2026 trips with negative fares, labelled good (staged); see packet/06-premortem.md",
            "raw_file": _rel(raw), "raw_sha256": _sha(raw),
            "original_clean": _rel(clean), "original_clean_sha256": _sha(clean), "original_rows": int(len(orig)),
            "controlled_clean": _rel(out), "controlled_clean_sha256": _sha(out), "controlled_rows": int(len(cf)),
            "added": {"rows": n, "seed": seed, "chosen_from": int(len(candidates)),
                      "chosen_from_rule": "fare_amount < 0, no missing value in the five columns, drop-off not before "
                                          "pick-up (so the fare rule is the only one they break)",
                      "month_rows": rows, "clean_copy_rows": list(range(len(orig), len(cf)))},
            "fare_profile_min": {"original": profile(orig, "fare_amount")["min"],
                                 "controlled": profile(cf, "fare_amount")["min"]}}


def main():
    rec = make()
    RECORD.parent.mkdir(parents=True, exist_ok=True)
    RECORD.write_text(json.dumps(rec, indent=1) + "\n")
    print(f"controlled clean copy: {rec['controlled_clean']} ({rec['controlled_rows']} rows, "
          f"{rec['added']['rows']} added from {rec['added']['chosen_from']} candidates), sha256 "
          f"{rec['controlled_clean_sha256'][:12]}…; fare profile min {rec['fare_profile_min']['original']} -> "
          f"{rec['fare_profile_min']['controlled']}\nrecord: {_rel(RECORD)}")


if __name__ == "__main__":
    main()
