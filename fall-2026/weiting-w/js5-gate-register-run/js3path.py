"""Put JS3's and JS4's folders on sys.path.

Both live in sibling directories whose names contain hyphens, so neither is
importable as a package. Nothing is copied: JS5 imports JS3's filter and JS4's
claim code out of their own folders, so there is one `jobfilter` and one `claims`
in this repository and no chance of a drifted duplicate.
"""

from __future__ import annotations

import sys
from pathlib import Path

JS5_ROOT = Path(__file__).resolve().parent
JS3_ROOT = (JS5_ROOT.parent / "js3-filter-tool-score").resolve()
JS4_ROOT = (JS5_ROOT.parent / "js4-plan-evidence-memory").resolve()

for root in (JS3_ROOT, JS4_ROOT):
    if not root.is_dir():                                    # pragma: no cover
        raise RuntimeError(f"JS5 expects this folder to exist: {root}")
    if str(root) not in sys.path:
        sys.path.insert(0, str(root))
