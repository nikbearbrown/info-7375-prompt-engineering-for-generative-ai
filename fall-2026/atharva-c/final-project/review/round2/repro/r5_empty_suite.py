import sys; from pathlib import Path
ROOT = Path(__file__).resolve().parents[3]; sys.path.insert(0, str(ROOT))
from sf import evaluate as EV
res = EV.evaluate(ROOT, [], "heldout")
try: EV.report(res, "t", "U")
except Exception as e: print("report() on an empty suite:", type(e).__name__, e)
