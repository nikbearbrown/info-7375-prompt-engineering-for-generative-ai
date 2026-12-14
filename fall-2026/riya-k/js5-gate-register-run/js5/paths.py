"""Where things are, and the earlier assignments' code this one builds on (imported, not copied)."""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent          # js5-gate-register-run/
RIYA = ROOT.parent                                     # fall-2026/riya-k/
JS3 = RIYA / "js3-filter-tool-score"
JS4 = RIYA / "js4-plan-evidence-memory"
FILTER_FILE = JS3 / "filters" / "filter-v1.1.json"

for p in (JS3, JS4):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))
