"""Rebuild the two committed data slices from the public TLC file (optional; the slices are committed).

    curl -L -o yellow_tripdata_2024-01.parquet https://d37ci6vzurychx.cloudfront.net/trip-data/yellow_tripdata_2024-01.parquet
    python data/make_data.py yellow_tripdata_2024-01.parquet

Expected source sha256: c4d59da7bbc8abaeeeb1727947ee93d9891a71acb42854bd80db1571b2030510 (recorded 2026-10-09).
Writes data/dev_clean.parquet (pickups Jan 1-10), data/heldout_clean.parquet (Jan 11-20) and
data/reserve_clean.parquet (Jan 21-31), 5,000 rows each, reservoir sample with a fixed seed, ordered by pickup time.
"clean" means "not faulted by us": these are real records and keep TLC's own quirks (see data/DATA.md).
"""

import hashlib
import sys
from pathlib import Path

import duckdb

SRC_SHA = "c4d59da7bbc8abaeeeb1727947ee93d9891a71acb42854bd80db1571b2030510"
SLICES = {
    "dev_clean": ("2024-01-01", "2024-01-11", 7),
    "heldout_clean": ("2024-01-11", "2024-01-21", 11),
    "reserve_clean": ("2024-01-21", "2024-02-01", 13),
}


def sha256(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def main(src: str) -> int:
    got = sha256(Path(src))
    if got != SRC_SHA:
        print(f"warning: source sha256 {got} differs from the recorded {SRC_SHA}")
    out = Path(__file__).resolve().parent
    con = duckdb.connect()
    for name, (lo, hi, seed) in SLICES.items():
        dest = out / f"{name}.parquet"
        con.execute(f"""
            copy (
              select * from (
                select * from read_parquet('{src}')
                where tpep_pickup_datetime >= timestamp '{lo}' and tpep_pickup_datetime < timestamp '{hi}'
              ) using sample reservoir(5000 rows) repeatable ({seed})
              order by tpep_pickup_datetime, tpep_dropoff_datetime, PULocationID, DOLocationID, total_amount
            ) to '{dest}' (format parquet, compression zstd)
        """)
        print(name, sha256(dest))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
