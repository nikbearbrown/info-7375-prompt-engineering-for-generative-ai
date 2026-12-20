from pathlib import Path
from sf import faults as F
from sf.db import Sandbox
from sf.policy import Policy
R = Path.cwd()
pol = Policy(R, "evaluate")
cat = F.catalogue(pol)
for sl in ["dev", "heldout"]:
    sb = Sandbox({sl: R/f"data/{sl}_clean.parquet"}, pol)
    for f in cat:
        F.apply(sb, sl, "x", f); F.apply(sb, sl, "y", f)
        det = sb.table_digest("x") == sb.table_digest("y")
        d = sb.diff_rows(sl, "x")
        print(sl, f["id"], f["kind"], f["column"], "stated", f["rows"], "changed", d, "det", det)
    # swap sanity on dev
sb = Sandbox({"dev": R/"data/dev_clean.parquet"}, pol)
f = [x for x in cat if x["id"]=="D03"][0]; F.apply(sb,"dev","s",f)
print(sb._con.execute('select count(*) from s join dev using(_rid) where s.tpep_pickup_datetime = dev.tpep_dropoff_datetime and s.tpep_dropoff_datetime = dev.tpep_pickup_datetime and dev.tpep_pickup_datetime<>dev.tpep_dropoff_datetime').fetchone())
print("dev dropoff<pickup clean:", sb._con.execute('select count(*) from dev where tpep_dropoff_datetime < tpep_pickup_datetime').fetchone())
print("dev nulls:", sb._con.execute('select count(*)-count(fare_amount), count(*)-count(DOLocationID), count(*)-count(passenger_count), count(*)-count(store_and_fwd_flag) from dev').fetchone())
