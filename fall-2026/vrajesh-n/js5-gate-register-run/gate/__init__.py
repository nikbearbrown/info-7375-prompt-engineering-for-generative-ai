"""The human approval gate (APPROVAL.md). Fingerprint-bound, expiring, scoped; says APPROVED, REFUSED, DEFERRED or ESCALATED."""
import json
from pathlib import Path


def limits():
    return json.loads((Path(__file__).with_name("limits.json")).read_text(encoding="utf-8"))
