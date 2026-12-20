"""Make the JS5 folder importable (gate/, verify_checks.py, recompute_skip.py) for these tests."""

import sys
from pathlib import Path

JS5_DIR = str(Path(__file__).resolve().parents[1])
if JS5_DIR not in sys.path:
    sys.path.insert(0, JS5_DIR)
