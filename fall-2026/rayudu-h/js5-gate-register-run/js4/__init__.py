"""Job-Search Agent 4: plan (PLAN.md), evidence checks, versioned shared memory, two workers."""
import hashlib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def plan_sha256() -> str:
    return hashlib.sha256((ROOT / "PLAN.md").read_bytes()).hexdigest()
