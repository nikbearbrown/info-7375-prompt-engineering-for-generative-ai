import sys, json; from pathlib import Path
ROOT = Path(__file__).resolve().parents[3]; sys.path.insert(0, str(ROOT))
from sf import explain as XP, faults as F
from sf.evaluate import SLICES
from sf.db import Sandbox
from sf.policy import Policy
run = ROOT/"out/run-20261214-heuristic-v2"; prop = json.loads((run/"proposal.json").read_text())
pol = Policy(ROOT, "evaluate"); sb = Sandbox({"dev": ROOT/SLICES["dev"], "heldout": ROOT/SLICES["heldout"]}, pol)
orc = F.oracles(pol)
exs = [XP.explain_fault(sb, "dev" if f["split"] == "dev" else "heldout", f, orc[f["id"]], prop["suite"]) for f in F.catalogue(pol)]
md = XP.render(exs, prop["run_id"])
print("identical to committed explain.md:", md == (run/"explain.md").read_text())
for e in exs:
    if e["change"] == "value":
        print(e["id"], "changed", e["changed"], "catches", e["suite_catches"])
