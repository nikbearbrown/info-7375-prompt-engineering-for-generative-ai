import json, sys
from pathlib import Path
from sf import spec as SP, faults as F, loop as L
from sf.db import Sandbox
from sf.policy import Policy, PolicyViolation
R = Path.cwd()
sb = Sandbox({"dev": R/"data/dev_clean.parquet"}, Policy(R, "loop"))
cols = sb.columns("dev")
print("cols", cols)
# 1. paren breakout in expr
for e in ["0), true) or coalesce((1=1", "fare_amount > 0 /* tpep_pickup_datetime */", "1=1 /*"]:
    try:
        s = SP.validate({"id":"x","type":"expression","expr":e}, cols)
        sql = SP.compile_sql(s, "dev"); print("ACCEPTED:", repr(e), "->", sql)
        try: print("   sandbox result:", sb._con.execute(sql).fetchone())
        except Exception as ex: print("   sandbox error:", type(ex).__name__, str(ex)[:120])
    except SP.SpecError as ex: print("rejected", repr(e), ex)
# 2. runtime type errors from valid specs
for e in ["store_and_fwd_flag + 1 > 0", "epoch(fare_amount) > 0", "abs(store_and_fwd_flag) > 0"]:
    s = SP.validate({"id":"x","type":"expression","expr":e}, cols)
    try: print("ok", e, sb.failing(s, "dev"))
    except Exception as ex: print("VALID SPEC CRASHES:", e, type(ex).__name__, str(ex)[:100])
# 3. case-insensitive path bypass
p = Policy(R, "loop")
for path in ["data/HELDOUT_CLEAN.parquet", "data/heldout_clean.PARQUET", "out/run-20261213-heuristic/eval/result.json"]:
    try: print("check_read allowed:", path, p.check_read(path), Path(R/path).exists())
    except PolicyViolation as ex: print("blocked", path, ex)
