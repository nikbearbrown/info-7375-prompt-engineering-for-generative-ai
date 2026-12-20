import sys, json; from pathlib import Path
ROOT = Path(__file__).resolve().parents[3]; sys.path.insert(0, str(ROOT))
from sf import evaluate as EV
run = ROOT/"out/run-20261214-heuristic-v2"; prop = json.loads((run/"proposal.json").read_text())
status = EV.export_status(ROOT, prop)
res = EV.evaluate(ROOT, prop["suite"], "heldout", seeds=10)
md = EV.report(res, prop["run_id"], status)
Path("r3_report.md").write_text(md)
print("identical to committed report.md:", md == (run/"eval/report.md").read_text())
