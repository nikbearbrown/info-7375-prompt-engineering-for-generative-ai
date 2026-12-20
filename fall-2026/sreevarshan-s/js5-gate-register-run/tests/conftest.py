"""Shared fixtures. Tests never read the sibling JS2-JS4 folders and never use the network.

`fake_sources` builds a small synthetic source tree with the same layout and shapes as
the real originals (47 passed postings, 14/19/14), plus one failed row per board, three
extra claims, a candidate block and persona contact details that must all be left out.
"""
from __future__ import annotations

import hashlib
import json
import shutil
from pathlib import Path

import pytest

from js5 import bundle_inputs as bi

REPO = Path(__file__).resolve().parents[1]

FAKE_CONTACTS = ("fake.person@example.com", "(617) 555-0100", "linkedin.com/in/fake-person",
                 "github.com/fake-person", "Fakeville, MA")


def _claim(label="insufficient"):
    return {"proposed": label, "field": None, "quote": None, "note": "synthetic", "my_label": label}


def _write_json(path: Path, obj) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, indent=2), encoding="utf-8")


def make_fake_sources(root: Path) -> Path:
    filter_results, packet_postings, liveness, n = {}, [], [], 0
    raw = {}
    for board, (ats, name) in bi.RAW_FILES.items():
        rows, recs = [], []
        for i in range(bi.BOARD_COUNTS[board] + 1):
            pid = (8000000 + i) if ats == "greenhouse" else f"00000000-0000-4000-8000-{i:012d}"
            passed = i < bi.BOARD_COUNTS[board]
            title = f"Synthetic Data Engineer {board} {i}"
            rows.append({"id": str(pid), "title": title, "passed": passed, "reason": "title_match",
                         "matched_words": {"role": ["data engineer"], "topic": [], "reject": []},
                         "description_available": ats == "lever",
                         "topic_evidence": "insufficient"})
            if ats == "greenhouse":
                recs.append({"absolute_url": f"https://example.org/{board}/{pid}", "id": pid,
                             "title": title, "location": {"name": "Seattle, WA"},
                             "education": "education_required"})
            else:
                recs.append({"id": pid, "text": title, "hostedUrl": f"https://example.org/{pid}",
                             "categories": {"location": "New York, NY"}, "descriptionPlain": "synthetic"})
            if passed:
                n += 1
                packet_postings.append({
                    "n": n, "board": board, "id": pid, "company": board.title(), "company_note": "",
                    "title": title, "source_url": f"https://example.org/{board}/{pid}",
                    "filter_reason": "title_match",
                    "filter_matched_words": {"role": ["data engineer"], "topic": [], "reject": []},
                    "evidence_available": {"structured": {"location.name": "Seattle, WA"}, "text_fields": {}},
                    "missing_fields": [],
                    "claims": {**{c: _claim("supported" if c == "role_type" else "insufficient")
                                  for c in bi.CLAIMS},
                               "masters_ok": _claim(), "years_within_reach": _claim(),
                               "asks_python": _claim()},
                })
                liveness.append({"id": str(pid), "board": board, "ats": ats, "title": title,
                                 "status": "live", "checked_at": "2026-11-30T16:59:42+00:00"})
        filter_results[board] = rows
        raw[board] = {"jobs": recs, "meta": {"total": 999}} if ats == "greenhouse" else recs

    o = {k: root / v for k, v in bi.ORIGINALS.items()}
    _write_json(o["filter"], filter_results)
    o["scorer"].parent.mkdir(parents=True, exist_ok=True)
    o["scorer"].write_text("# synthetic scorer\n", encoding="utf-8")
    _write_json(o["packet"], {
        "status": "Synthetic packet, labels by a test fixture",
        "candidate": "Fake Person: " + "; ".join(FAKE_CONTACTS),
        "claims": list(bi.CLAIMS) + ["masters_ok", "years_within_reach", "asks_python"],
        "postings": packet_postings})
    for board in bi.RAW_FILES:
        _write_json(o[f"raw_{board}"], raw[board])
    _write_json(o["liveness"], {
        "run": {"started_at": "2026-11-30T16:59:42+00:00", "counts": {"live": 47}},
        "results": liveness})
    _write_json(o["profile"], {
        "candidate": {"name": "Fake Person", "email": FAKE_CONTACTS[0], "phone": FAKE_CONTACTS[1],
                      "linkedin": FAKE_CONTACTS[2], "github": FAKE_CONTACTS[3],
                      "location": FAKE_CONTACTS[4]},
        "needs_sponsorship": True,
        "target_role": {"excluded": "roles requiring active security clearance"},
        "visa": {"current_status": "F-1 OPT (synthetic)", "opt_end_date": "2027-01-31"},
        "geography": {"current_location": FAKE_CONTACTS[4], "open_to_remote": True}})
    return root


@pytest.fixture
def fake_sources(tmp_path) -> Path:
    return make_fake_sources(tmp_path / "sources")


@pytest.fixture
def fake_repo(tmp_path) -> Path:
    repo = tmp_path / "repo"
    repo.mkdir()
    return repo


@pytest.fixture
def real_bundle_copy(tmp_path) -> Path:
    """A copy of this repo's committed inputs/ in a temp folder, safe to tamper with."""
    repo = tmp_path / "copy"
    shutil.copytree(REPO / "inputs", repo / "inputs")
    return repo


def tree_state(root: Path) -> dict[str, tuple[str, int]]:
    """sha256 and mtime_ns of every file under root."""
    return {p.relative_to(root).as_posix(): (hashlib.sha256(p.read_bytes()).hexdigest(), p.stat().st_mtime_ns)
            for p in sorted(root.rglob("*")) if p.is_file()}


# ---------------------------------------------------------------- synthetic gate evidence

GOOD_LABELS = {"role_type": "supported", "us_location": "supported", "early_career_level": "insufficient",
               "regular_role": "insufficient", "offers_sponsorship": "insufficient",
               "no_clearance": "insufficient"}
FRESH_START = "2026-12-01T09:00:00Z"   # synthetic liveness time used with the clock below
FRESH_NOW = "2026-12-01T12:00:00Z"


def syn(n: int, title: str = "Machine Learning Engineer", *, board: str = "stripe", status: str = "live",
        text: str = "", score: int = 60, **labels) -> dict:
    """One SYNTHETIC posting evidence record in the shape js5.evidence produces."""
    ats = "lever" if board == "spotify" else "greenhouse"
    pid = f"00000000-0000-4000-8000-{n:012d}" if ats == "lever" else str(9000000 + n)
    return {"board": board, "ats": ats, "id": pid, "title": title,
            "url": f"https://example.org/synthetic/{pid}",
            "labels": {**GOOD_LABELS, **labels},
            "liveness": {"status": status, "checked_at": FRESH_START if status in ("live", "gone") else None},
            "text": text, "location": "Synthetic, US", "score": score, "synthetic": True}


def syn_snapshot(postings, started_at: str = FRESH_START):
    from js5 import evidence
    return evidence.Snapshot(postings=list(postings), started_at=started_at,
                             files={"inputs/SYNTHETIC": "0" * 64}, root=None, synthetic=True)


# ---------------------------------------------------------------- seeded test proposal (real Nov-30 files, test clock)

SEEDED_BUILD = "2026-12-01T12:00:00Z"     # 43 h after the real liveness run: fresh (SEEDED clock, not an observation)
SEEDED_APPROVE = "2026-12-01T12:30:00Z"
SEEDED_RUN = "2026-12-01T13:00:00Z"


def seeded_root(tmp: Path) -> Path:
    """A copy of the real inputs/ and APPROVAL.md in tmp, so files can be tampered with."""
    root = tmp / "root"
    shutil.copytree(REPO / "inputs", root / "inputs")
    shutil.copy2(REPO / "APPROVAL.md", root / "APPROVAL.md")
    return root


def seeded_proposal(root: Path) -> dict:
    from js5 import evidence, gate
    res = gate.run(evidence.load_snapshot(root), SEEDED_BUILD, test_mode=True, spec_path=root / "APPROVAL.md")
    return res.proposal
