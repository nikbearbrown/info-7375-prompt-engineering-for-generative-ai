"""Shared fixtures (the gate helpers are copied from eng_job_5 tests/conftest.py). Tests never use the network
and never run ssh-keygen: every ssh-keygen call is replaced by a fake."""
from __future__ import annotations

import shutil
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]

GOOD_LABELS = {"role_type": "supported", "us_location": "supported", "early_career_level": "insufficient",
               "regular_role": "insufficient", "offers_sponsorship": "insufficient",
               "no_clearance": "insufficient"}
FRESH_START = "2026-12-01T09:00:00Z"   # synthetic liveness time used with the clock below
FRESH_NOW = "2026-12-01T12:00:00Z"


def syn(n: int, title: str = "Machine Learning Engineer", *, board: str = "stripe", status: str = "live",
        text: str = "", score: int = 60, **labels) -> dict:
    """One SYNTHETIC posting evidence record in the shape agent.evidence produces."""
    ats = "lever" if board == "spotify" else "greenhouse"
    pid = f"00000000-0000-4000-8000-{n:012d}" if ats == "lever" else str(9000000 + n)
    return {"board": board, "ats": ats, "id": pid, "title": title,
            "url": f"https://example.org/synthetic/{pid}",
            "labels": {**GOOD_LABELS, **labels},
            "liveness": {"status": status, "checked_at": FRESH_START if status in ("live", "gone") else None},
            "text": text, "location": "Synthetic, US", "score": score, "synthetic": True}


def syn_snapshot(postings, started_at: str = FRESH_START):
    from agent import evidence
    return evidence.Snapshot(postings=list(postings), started_at=started_at,
                             files={"inputs/SYNTHETIC": "0" * 64}, root=None, synthetic=True)


SEEDED_BUILD = "2026-12-01T12:00:00Z"     # 43 h after the real liveness run: fresh (SEEDED clock, not an observation)
SEEDED_APPROVE = "2026-12-01T12:30:00Z"
SEEDED_RUN = "2026-12-01T13:00:00Z"


def seeded_root(tmp: Path) -> Path:
    """A copy of the real inputs/ and APPROVAL.md in tmp, so files can be tampered with."""
    root = tmp / "root"
    shutil.copytree(REPO / "inputs", root / "inputs")
    shutil.copy2(REPO / "APPROVAL.md", root / "APPROVAL.md")
    return root


def seeded_proposal(root: Path, *, test_mode: bool = True) -> dict:
    from agent import evidence, gate
    res = gate.run(evidence.load_snapshot(root), SEEDED_BUILD, test_mode=test_mode, spec_path=root / "APPROVAL.md")
    return res.proposal
