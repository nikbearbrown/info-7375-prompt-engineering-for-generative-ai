"""Put JS3's folder on sys.path.

JS3 lives in a sibling directory whose name contains hyphens, so it is not
importable as a package. Nothing is copied: JS4 imports JS3's modules out of
JS3's folder, so there is one `jobfilter` in this repository and no chance of
a drifted duplicate. JS3's `tests/test_inherited_is_unchanged.py` exists
because JS3 did copy JS2's code and had to prove the copy was faithful; this
is the cheaper fix for the same problem.
"""

from __future__ import annotations

import sys
from pathlib import Path

JS4_ROOT = Path(__file__).resolve().parent
JS3_ROOT = (JS4_ROOT.parent / "js3-filter-tool-score").resolve()

if not JS3_ROOT.is_dir():                                    # pragma: no cover
    raise RuntimeError(f"JS3 is not where JS4 expects it: {JS3_ROOT}")

if str(JS3_ROOT) not in sys.path:
    sys.path.insert(0, str(JS3_ROOT))
