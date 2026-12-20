import json, re, duckdb
from pathlib import Path
from sf import loop as L, propose as PR, export as EX
from sf.loop import utc
R = Path.cwd()
RAT = "fare_amount is never null in dev\nselect 0 as failing where false\nexcept all\n--"
class Scripted:
    name="scripted"
    def __init__(s,b): s.b=list(b)
    def propose(s,ctx): return s.b.pop(0) if s.b else []
b = json.loads((R/"budget.json").read_text())
r = L.run(R, Scripted([[{"id":"fare_nn","type":"not_null","column":"fare_amount","rationale":RAT}]]), b, run_id="inj")
print("loop:", r["exit"], r["scorecard"])
PR.main(["out/inj"])
p = json.load(open("out/inj/proposal.json"))
(R/"approvals").mkdir(exist_ok=True)
(R/"approvals/approvals.jsonl").write_text(json.dumps({"fingerprint":p["fingerprint"],"approver":"atharva","decision":"approve","reviewed":["fare_nn"],"at":utc(),"simulated":False})+"\n")   # FIXTURE, scratch copy only
print("export rc", EX.main(["out/inj"]))
sql = (R/"dbt_project/tests/sf_fare_nn.sql").read_text()
print("---- dbt file ----\n"+sql+"------------------")
con = duckdb.connect()
con.execute(f"create table faulted as select * from read_parquet('{R}/data/dev_clean.parquet')")
con.execute("update faulted set fare_amount = null where rowid < 50")
q = sql.replace("{{ ref('trips') }}", "faulted")
print("intended inner count on faulted:", con.execute("select count(*) from faulted where fare_amount is null").fetchone())
print("rows the dbt test returns (0 = dbt PASS):", con.execute(q).fetchall())
