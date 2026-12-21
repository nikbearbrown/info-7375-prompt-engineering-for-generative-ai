"""Version 2's data, built before any version 2 run (packet/version-2-decisions.md).

  .venv/bin/python build_v2.py

Development copies (data/v2/, from the September months version 1 already downloaded to data/raw/):
  yellow   data/v2/clean.parquet         green   data/v2/green/clean.parquet
Held-out sets (data/heldout-v2/<name>/, never committed), frozen in heldout/MANIFEST-v2.json:
  yellow-2026-10-v2   yellow October 2026, rebuilt: scored before the gate (not unseen)
  yellow-2026-06-v2   yellow June 2026, never opened before: version 2's unseen result, scored once after approval
  green-2026-10-v2    green October 2026, rebuilt: scored once after approval of a version 2 green run

Every copy: version 2's cleaning rules on the whole month (datasentry/cleaning.py), then a 10,000-row sample with seed
7375. Each held-out set is planted with the same five defect types as version 1's (plant_five.py), with new seeds: a
plant_five answer key depends only on its seed and the row count, so a version 1 seed would give a version 1 answer key.
A month version 1 already downloaded is reused only if its sha256 matches heldout/MANIFEST.json; June is downloaded.
Refuses to overwrite heldout/MANIFEST-v2.json: a held-out set is frozen once.
"""
import hashlib
import json
import platform
import shutil
import sys
import urllib.request
from pathlib import Path

import pandas as pd
import pyarrow

from datasentry import cleaning
from plant_five import TYPES, plant

HERE = Path(__file__).resolve().parent
BASE = "https://d37ci6vzurychx.cloudfront.net/trip-data"
OUT = HERE / "data" / "heldout-v2"
MANIFEST = HERE / "heldout" / "MANIFEST-v2.json"
V1_MANIFEST = HERE / "heldout" / "MANIFEST.json"
DEV_RECORD = HERE / "results" / "2026-12-18-v2-data" / "data.json"

SETS = [
    {"name": "yellow-2026-10-v2", "file": "yellow_tripdata_2026-10.parquet", "prefix": "tpep", "period": "2026-10",
     "plant_seed": 3026, "v1_set": "yellow-2026-10",
     "role": "scored before the gate and shown there, so not unseen (version 1's October, rebuilt)"},
    {"name": "yellow-2026-06-v2", "file": "yellow_tripdata_2026-06.parquet", "prefix": "tpep", "period": "2026-06",
     "plant_seed": 3006, "v1_set": None,
     "role": "version 2's unseen result: scored once, only with the first version 2 yellow run Ethan approves"},
    {"name": "green-2026-10-v2", "file": "green_tripdata_2026-10.parquet", "prefix": "lpep", "period": "2026-10",
     "plant_seed": 3610, "v1_set": "green-2026-10",
     "role": "transfer test: scored once, only after Ethan approves a version 2 green run (version 1's green "
             "October, never scored, rebuilt)"},
]
DEV = [{"table": "yellow", "prefix": "tpep", "period": "2026-09", "raw": HERE / "data" / "raw" / "yellow_tripdata_2026-09.parquet",
        "out": HERE / "data" / "v2" / "clean.parquet"},
       {"table": "green", "prefix": "lpep", "period": "2026-09", "raw": HERE / "data" / "raw" / "green_tripdata_2026-09.parquet",
        "out": HERE / "data" / "v2" / "green" / "clean.parquet"}]


def sha256(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _cols(prefix):
    return [f"{prefix}_pickup_datetime", f"{prefix}_dropoff_datetime", "passenger_count", "trip_distance", "fare_amount"]


def _clean(raw, prefix, period, n):
    month = pd.read_parquet(raw, columns=_cols(prefix))
    clean, removed = cleaning.clean_v2(month, f"{prefix}_pickup_datetime", f"{prefix}_dropoff_datetime", period)
    return month, cleaning.sample(clean, n=n), removed


def build_set(spec, raw, out_root, n=cleaning.N):
    d = Path(out_root) / spec["name"]
    (d / "planted").mkdir(parents=True, exist_ok=True)
    month, clean, removed = _clean(raw, spec["prefix"], spec["period"], n)
    clean.to_parquet(d / "clean.parquet", index=False)
    pick, drop = f"{spec['prefix']}_pickup_datetime", f"{spec['prefix']}_dropoff_datetime"
    plant(clean, spec["plant_seed"], d / "planted", pickup=pick, dropoff=drop)
    files = {"raw/" + spec["file"]: sha256(raw), "clean.parquet": sha256(d / "clean.parquet")}
    files.update({f"planted/{t}.parquet": sha256(d / "planted" / f"{t}.parquet") for t in TYPES})
    files["planted/answer_key.json"] = sha256(d / "planted" / "answer_key.json")
    print(f"{spec['name']}: {len(month):,} rows in the month -> {n:,} clean, planted with seed {spec['plant_seed']}")
    return {"name": spec["name"], "role": spec["role"], "plant_seed": spec["plant_seed"],
            "source_url": f"{BASE}/{spec['file']}", "columns": _cols(spec["prefix"]),
            "sample_seed": cleaning.SEED, "sample_rows": n, "clean_rules": cleaning.RULES_TEXT,
            "rows_in_month": int(len(month)), "removed_by_cleaning_rules": removed, "defect_types": TYPES,
            "sha256": files}


def build_dev(spec, raw, out, n=cleaning.N):
    out = Path(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    month, clean, removed = _clean(raw, spec["prefix"], spec["period"], n)
    clean.to_parquet(out, index=False)
    print(f"{spec['table']} development {spec['period']}: {len(month):,} rows in the month -> {n:,} clean")
    return {"table": spec["table"], "raw_file": Path(raw).name, "raw_sha256": sha256(raw), "rows_in_month": int(len(month)),
            "removed_by_cleaning_rules": removed, "sample_seed": cleaning.SEED, "sample_rows": n,
            "clean_rules": cleaning.RULES_TEXT, "clean_file": str(out.relative_to(HERE)) if out.is_relative_to(HERE) else str(out),
            "clean_sha256": sha256(out)}


def _raw_for(spec):
    """The downloaded month in the set's own folder: version 1's copy if its sha256 matches heldout/MANIFEST.json,
    else a fresh download."""
    raw = OUT / spec["name"] / spec["file"]
    raw.parent.mkdir(parents=True, exist_ok=True)
    if raw.exists():
        return raw
    if spec["v1_set"]:
        v1 = next(s for s in json.loads(V1_MANIFEST.read_text())["sets"] if s["name"] == spec["v1_set"])
        old = HERE / "data" / "heldout" / spec["v1_set"] / spec["file"]
        if old.exists() and sha256(old) == v1["sha256"]["raw/" + spec["file"]]:
            shutil.copyfile(old, raw)
            return raw
    url = f"{BASE}/{spec['file']}"
    print(f"downloading {url}")
    urllib.request.urlretrieve(url, raw)
    return raw


def main(manifest=MANIFEST):
    manifest = Path(manifest)
    if manifest.exists():
        sys.exit(f"refused: {manifest} exists; a held-out set is frozen once")
    dev = [build_dev(s, s["raw"], s["out"]) for s in DEV]
    sets = [build_set(s, _raw_for(s), OUT) for s in SETS]
    keys = [s["sha256"]["planted/answer_key.json"] for s in json.loads(V1_MANIFEST.read_text())["sets"] + sets]
    if len(keys) != len(set(keys)):
        sys.exit("refused: two frozen sets share an answer key; nothing was frozen")
    manifest.parent.mkdir(parents=True, exist_ok=True)
    manifest.write_text(json.dumps({
        "what": "version 2's held-out sets for DataSentry, frozen before any version 2 run; the data is not committed",
        "decisions": "packet/version-2-decisions.md", "data_folder": "data/heldout-v2/<name>/ (on this machine only)",
        "python": platform.python_version(), "pandas": pd.__version__, "pyarrow": pyarrow.__version__,
        "sets": sets}, indent=1) + "\n")
    DEV_RECORD.parent.mkdir(parents=True, exist_ok=True)
    DEV_RECORD.write_text(json.dumps({"what": "version 2's development copies (built by build_v2.py)", "copies": dev},
                                     indent=1) + "\n")
    print(f"wrote {manifest.relative_to(HERE) if manifest.is_relative_to(HERE) else manifest} and "
          f"{DEV_RECORD.relative_to(HERE)}")


if __name__ == "__main__":
    main()
