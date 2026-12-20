import json, shutil, tempfile
from pathlib import Path
from sf import spec as SP, loop as L
from sf.db import Sandbox
from sf.policy import Policy
R = Path.cwd()
sb = Sandbox({"dev": R/"data/dev_clean.parquet"}, Policy(R, "loop")); cols = sb.columns("dev")
for e in ["fare_amount > 0), 1=1) or coalesce((1=1", "(fare_amount > 0), 1=1) and (1=0"]:
    try:
        s = SP.validate({"id":"x","type":"expression","expr":e}, cols); sql=SP.compile_sql(s,"dev")
        print("ACCEPTED", repr(e), "\n  ", sql, "\n   ->", sb._con.execute(sql).fetchone())
    except Exception as ex: print("err", repr(e), type(ex).__name__, str(ex)[:100])
# loop crash on a valid-but-ill-typed spec
class Scripted:
    name="scripted"
    def __init__(s,b): s.b=list(b)
    def propose(s,ctx): return s.b.pop(0) if s.b else []
b = json.loads((R/"budget.json").read_text())
try:
    r = L.run(R, Scripted([[{"id":"t1","type":"not_null","column":"fare_amount"},{"id":"bad","type":"expression","expr":"abs(store_and_fwd_flag) > 0"}]]), b, run_id="crash")
    print("exit", r["exit"])
except Exception as ex:
    print("LOOP RAISED:", type(ex).__name__, str(ex)[:80])
d = R/"out/crash"; print("files:", sorted(p.name for p in d.iterdir()))
print([json.loads(l)["event"] for l in (d/"trace.jsonl").read_text().splitlines()])
