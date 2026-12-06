"""S0: refuse to run unless the approved files are byte-identical to what Mayank approved (PLAN §2, review C12)."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

APPROVED_FILES = ("PLAN.md", "config/plan.json", "config/budgets.json", "config/claim-rules.json")


def hashes(root) -> dict:
    return {f: hashlib.sha256(Path(root, f).read_bytes()).hexdigest() for f in APPROVED_FILES}


def check(root) -> dict:
    p = Path(root, "config/plan-approval.json")
    if not p.exists():
        return {"ok": False, "reason": "plan not approved: config/plan-approval.json does not exist"}
    try:
        a = json.loads(p.read_text(encoding="utf-8"))
    except json.JSONDecodeError as e:
        return {"ok": False, "reason": f"approval file is not JSON: {e}"}
    if not str(a.get("approved_by", "")).strip() or not a.get("date"):
        return {"ok": False, "reason": "approval names no person or date"}
    now = hashes(root)
    bad = [{"file": f, "approved": a.get("sha256", {}).get(f), "now": now[f]} for f in APPROVED_FILES if a.get("sha256", {}).get(f) != now[f]]
    if bad:
        return {"ok": False, "reason": "plan changed since approval", "files": bad}
    return {"ok": True, "approved_by": a["approved_by"], "date": a["date"], "how": a.get("how")}
