"""COPIED from my JS4 tools/ on 2026-12-14 (writes now go through js5/io.py). PLAN v1.3 §12.1: run the file-based recount (js4/recount.py) on a SAVED run, with its saved digest and the planted one.
Usage: python3 tools/recount_files.py day2  ->  prints, and writes out/<run>/digest_check_v13.json"""
import json, sys
from pathlib import Path
sys.path.insert(0, ".")
from js4 import recount
from js5 import io
run = sys.argv[1]; root = Path(".")
dg = json.loads((root / f"out/{run}/digest.json").read_text())
planted = json.loads((root / "fixtures/digest_planted.json").read_text())
diff, remembered, truth = recount.rederive(root, run)
real = recount.check(root, run, dg); pl = recount.check(root, run, {**dg, **planted["override"]})
print(f"run {run}: memory read v{diff['memory_version_read']} ({len(remembered)} postings); re-derived from the corpus files: " + ", ".join(f"{k} {len(v)}" for k, v in truth.items()))
print(f"saved digest {dg}")
print(f"real digest mismatches: {real}")
print(f"planted digest ({planted['override']}) mismatches: {pl}")
io.write(f"out/{run}/digest_check_v13.json", json.dumps({"method": "js4/recount.py, from saved files only", "rederived_counts": {k: len(v) for k, v in truth.items()},
    "digest": dg, "digest_mismatches": real, "planted_override": planted["override"], "planted_mismatches": pl}, indent=1))
