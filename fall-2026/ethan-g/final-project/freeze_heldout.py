"""Step 1: freeze the held-out sets, before any development run.

  python freeze_heldout.py

Three held-out sets, from public NYC TLC trip records, set aside before anything is tuned on them:

  yellow-2026-10   yellow taxi, October 2026: the main held-out test (the month after development, September 2026)
  yellow-2025-02   yellow taxi, February 2025: an older month, to see whether checks hold across drift
  green-2026-10    green taxi, October 2026: a different table, for a transfer test

Each set is cleaned by the same two rules as the development data (get_data.py: no missing values in the five columns,
fare not negative, drop-off not before pick-up), sampled to 10,000 rows, and planted with the five defect types using a
seed never used anywhere else. The data stays on this machine under data/heldout/ (never committed). Only
heldout/MANIFEST.json is committed: the source URL, seeds, versions, column types and the sha256 of every file, so the
git history shows these sets were fixed before any run, and anyone can rebuild them and get the same hashes.

Refuses to overwrite an existing manifest: a held-out set is frozen once.
"""
import hashlib, json, platform, sys, urllib.request
from pathlib import Path
import pandas as pd
import pyarrow
from plant_five import plant, TYPES

HERE = Path(__file__).resolve().parent
BASE = "https://d37ci6vzurychx.cloudfront.net/trip-data"
OUT = HERE / "data" / "heldout"
MANIFEST = HERE / "heldout" / "MANIFEST.json"
N = 10_000
SAMPLE_SEED = 7375

SETS = [
    {"name": "yellow-2026-10", "file": "yellow_tripdata_2026-10.parquet", "prefix": "tpep", "plant_seed": 1026,
     "role": "main held-out test: the month after development (September 2026)"},
    {"name": "yellow-2025-02", "file": "yellow_tripdata_2025-02.parquet", "prefix": "tpep", "plant_seed": 225,
     "role": "drift check: an older month"},
    {"name": "green-2026-10", "file": "green_tripdata_2026-10.parquet", "prefix": "lpep", "plant_seed": 2610,
     "role": "transfer test: a different table (green taxi), the same month as the main test"},
]


def sha256(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def freeze(s):
    pick, drop = f"{s['prefix']}_pickup_datetime", f"{s['prefix']}_dropoff_datetime"
    cols = [pick, drop, "passenger_count", "trip_distance", "fare_amount"]
    d = OUT / s["name"]
    raw = d / s["file"]
    d.mkdir(parents=True, exist_ok=True)
    url = f"{BASE}/{s['file']}"
    if not raw.exists():
        print(f"downloading {url}")
        urllib.request.urlretrieve(url, raw)
    month = pd.read_parquet(raw, columns=cols)
    types = {c: str(t) for c, t in month.dtypes.items()}
    real = {"rows_in_month": int(len(month)),
            "negative_fare_rows": int((month.fare_amount < 0).sum()),
            "dropoff_before_pickup_rows": int((month[drop] < month[pick]).sum()),
            "rows_with_a_missing_value": int(month.isna().any(axis=1).sum())}
    ok = month.dropna()
    ok = ok[(ok.fare_amount >= 0) & (ok[drop] >= ok[pick])]
    clean = ok.sample(n=N, random_state=SAMPLE_SEED).reset_index(drop=True)
    clean["passenger_count"] = clean["passenger_count"].astype("int64")
    clean_path = d / "clean.parquet"
    clean.to_parquet(clean_path, index=False)
    plant(clean, s["plant_seed"], d / "planted", pickup=pick, dropoff=drop)
    files = {"raw/" + s["file"]: sha256(raw), "clean.parquet": sha256(clean_path)}
    for t in TYPES:
        files[f"planted/{t}.parquet"] = sha256(d / "planted" / f"{t}.parquet")
    files["planted/answer_key.json"] = sha256(d / "planted" / "answer_key.json")
    print(f"{s['name']}: {real['rows_in_month']:,} rows in the month -> 10,000 clean, planted with seed {s['plant_seed']}")
    return {**{k: s[k] for k in ("name", "role", "plant_seed")}, "source_url": url, "columns": cols,
            "column_types_in_source": types, "sample_seed": SAMPLE_SEED, "sample_rows": N,
            "clean_rules": "no missing value in the five columns; fare_amount >= 0; drop-off >= pick-up",
            "defect_types": TYPES, "real_month_findings": real, "sha256": files}


def main():
    if MANIFEST.exists():
        sys.exit(f"refused: {MANIFEST.relative_to(HERE)} exists; a held-out set is frozen once")
    sets = [freeze(s) for s in SETS]
    MANIFEST.parent.mkdir(parents=True, exist_ok=True)
    m = {"what": "held-out sets for DataSentry, frozen before any development run; the data itself is not committed",
         "data_folder": "data/heldout/<name>/ (on this machine only)",
         "python": platform.python_version(), "pandas": pd.__version__, "pyarrow": pyarrow.__version__,
         "sets": sets}
    MANIFEST.write_text(json.dumps(m, indent=1) + "\n")
    print(f"wrote {MANIFEST.relative_to(HERE)}")


if __name__ == "__main__":
    main()
