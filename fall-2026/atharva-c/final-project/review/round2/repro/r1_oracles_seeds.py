"""Per fault, per slice, per seed 0..9: oracle clean/faulted failing counts, rows changed, table digest uniqueness,
and how many changed rows the oracle flags (row-level faults)."""
import sys; from pathlib import Path
ROOT = Path(__file__).resolve().parents[3]; sys.path.insert(0, str(ROOT))
from sf import faults as F, spec as SP, evaluate as EV
from sf.db import Sandbox
from sf.policy import Policy
pol = Policy(ROOT, "evaluate")
sb = Sandbox({"dev": ROOT/"data/dev_clean.parquet", "heldout": ROOT/"data/heldout_clean.parquet"}, pol)
cat, orc = F.catalogue(pol), F.oracles(pol)
for sl in ("dev", "heldout"):
    print("slice", sl, "rows", sb.row_count(sl))
    for f in cat:
        if sl == "dev" and f["split"] != "dev": continue
        o = SP.validate(orc[f["id"]], sb.columns(sl))
        res, digs = [], set()
        for k in range(10):
            g = F.reseeded(f, k); t = f"r_{f['id']}_{sl}_{k}"
            det = EV.detectable(sb, sl, g, orc[f["id"]], t)
            digs.add(sb.table_digest(t))
            res.append((det, sb.failing(o, t), sb.diff_rows(sl, t)))
        print(f"  {f['id']} oracle clean={sb.failing(o, sl)} err_if={o['error_if']} "
              f"faulted per seed={[r[1] for r in res]} changed={[r[2] for r in res]} all_det={all(r[0] for r in res)} distinct_tables={len(digs)}")
