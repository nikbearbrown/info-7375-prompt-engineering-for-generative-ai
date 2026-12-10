"""Shared helpers for the JS4 evidence scripts.

Evidence goes under <project>/evidence/js4/. agent/policy.py only allows agent writes under
out/, so these scripts (run by hand, not by the agent pipeline) check the resolved path is
inside evidence/js4/ themselves and never write anywhere else.
"""

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

EVIDENCE_DIR = ROOT / "evidence" / "js4"


def save_evidence(name, content):
    """Write evidence/js4/<name> (dict/list -> JSON). Refuses any path outside evidence/js4/."""
    target = (EVIDENCE_DIR / name).resolve()
    if not target.is_relative_to(EVIDENCE_DIR.resolve()):
        raise PermissionError(f"evidence write outside evidence/js4/ refused: {name}")
    target.parent.mkdir(parents=True, exist_ok=True)
    text = content if isinstance(content, str) else json.dumps(content, indent=2, ensure_ascii=False) + "\n"
    target.write_text(text, encoding="utf-8")
    return target.relative_to(ROOT)
