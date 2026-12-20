"""The green-taxi development sample (CONTRACT.md section 16: the green run "develops on a separate green development
sample, never on the frozen October set").

    .venv/bin/python get_green.py             # writes data/green/clean.parquet (never committed) and its record

Green taxi, September 2026: the month before the frozen green October 2026 set, with that set's five lpep columns,
cleaning rules and sample seed (freeze_heldout.py), so the only difference is the month. The raw month is downloaded
from the TLC's public trip-data address if it isn't already in data/raw/; if the download is refused, download it by
hand into data/raw/ and run this again.
"""
import hashlib
import json
import sys
import urllib.request
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent
MONTH = "2026-09"
FILE = f"green_tripdata_{MONTH}.parquet"
URL = f"https://d37ci6vzurychx.cloudfront.net/trip-data/{FILE}"
RAW = ROOT / "data" / "raw" / FILE
OUT = ROOT / "data" / "green" / "clean.parquet"
RECORD = ROOT / "results" / "2026-12-17-green-dev" / "data.json"
COLS = ["lpep_pickup_datetime", "lpep_dropoff_datetime", "passenger_count", "trip_distance", "fare_amount"]
SEED = 7375                  # the frozen sets' sample seed (freeze_heldout.SAMPLE_SEED)
N = 10_000
CLEAN_RULES = "no missing value in the five columns; fare_amount >= 0; drop-off >= pick-up"


def _sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def make(raw=RAW, out=OUT, n=N):
    month = pd.read_parquet(raw, columns=COLS)
    pick, drop = COLS[0], COLS[1]
    real = {"rows_in_month": int(len(month)), "negative_fare_rows": int((month.fare_amount < 0).sum()),
            "dropoff_before_pickup_rows": int((month[drop] < month[pick]).sum()),
            "rows_with_a_missing_value": int(month.isna().any(axis=1).sum())}
    ok = month.dropna()
    ok = ok[(ok.fare_amount >= 0) & (ok[drop] >= ok[pick])]
    clean = ok.sample(n=n, random_state=SEED).reset_index(drop=True)
    clean["passenger_count"] = clean["passenger_count"].astype("int64")
    out = Path(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    clean.to_parquet(out, index=False)
    return {"what": "the green development sample for the green transfer run (never the frozen green October set)",
            "source_url": URL, "raw_file": Path(raw).name, "raw_sha256": _sha(raw), "columns": COLS,
            "sample_seed": SEED, "sample_rows": n, "clean_rules": CLEAN_RULES, "clean_sha256": _sha(out),
            "real_month_findings": real}


def main():
    if not RAW.exists():
        RAW.parent.mkdir(parents=True, exist_ok=True)
        print(f"downloading {URL}")
        try:
            urllib.request.urlretrieve(URL, RAW)
        except Exception as e:
            RAW.unlink(missing_ok=True)
            sys.exit(f"the download failed ({type(e).__name__}: {e}). Download {URL} by hand into {RAW.parent}/ "
                     f"and run this again.")
    rec = make()
    RECORD.parent.mkdir(parents=True, exist_ok=True)
    RECORD.write_text(json.dumps(rec, indent=1) + "\n")
    f = rec["real_month_findings"]
    print(f"green {MONTH}: {f['rows_in_month']:,} rows in the month -> {rec['sample_rows']:,} clean "
          f"(seed {SEED}), sha256 {rec['clean_sha256'][:12]}…\nrecord: {RECORD.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
