"""Evaluation set integrity. Development events are run through the gate here. Held-out events are checked
for schema and frozen hashes only; their recorded run is eval/held_out/results.json (agent.eval_events)."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pytest

from agent import evidence, gate

EVAL = Path(__file__).resolve().parents[1] / "eval"
FIELDS = {"event_id", "id", "title", "board", "url", "labels", "liveness", "text", "expected_outcome", "reason",
          "expected_flags", "note", "synthetic"}
LABELS = {"role_type", "us_location", "early_career_level", "regular_role", "offers_sponsorship", "no_clearance"}
STARTED, NOW = "2026-12-01T09:00:00Z", "2026-12-01T12:00:00Z"


def load(name):
    return [json.loads(p.read_text()) for p in sorted((EVAL / name).glob("[DH][0-9][0-9]_*.json"))]


def snapshot(events):
    posts = [{"board": e["board"], "ats": "lever" if e["board"] == "spotify" else "greenhouse", "id": e["id"],
              "title": e["title"], "url": e["url"], "labels": e["labels"],
              "liveness": {"status": e["liveness"], "checked_at": STARTED if e["liveness"] in ("live", "gone") else None},
              "text": e["text"], "location": "Synthetic", "score": 60, "synthetic": True} for e in events]
    return evidence.Snapshot(postings=posts, started_at=STARTED, files={"eval/SYNTHETIC": "0" * 64}, root=None,
                             synthetic=True)


@pytest.mark.parametrize("name,count", [("development", 15), ("held_out", 10)])
def test_schema(name, count):
    events = load(name)
    assert len(events) == count
    for e in events:
        assert set(e) == FIELDS and set(e["labels"]) == LABELS and e["synthetic"] is True
        assert e["expected_outcome"] in ("propose", "skip", "defer", "escalate")
        assert (e["reason"] is None) == (e["expected_outcome"] == "propose")
        assert e["url"].startswith("https://example.org/synthetic/")
    assert len({(e["board"], e["id"]) for e in events}) == count


def test_held_out_is_frozen():
    lines = (EVAL / "held_out" / "FROZEN.sha256").read_text().splitlines()
    frozen = dict(reversed(line.split("  ", 1)) for line in lines)
    files = sorted(p.name for p in (EVAL / "held_out").glob("H[0-9][0-9]_*.json"))
    assert sorted(frozen) == files
    for name, sha in frozen.items():
        assert hashlib.sha256((EVAL / "held_out" / name).read_bytes()).hexdigest() == sha, f"{name} changed"


def test_held_out_has_the_five_failure_cases():
    reasons = {e["reason"] for e in load("held_out") if e["expected_outcome"] == "skip"}
    assert {"senior_role", "location_mismatch", "sponsorship_conflict", "gone", "keyword_only_role"} <= reasons


def test_development_set_matches_the_gate():
    events = load("development")
    got = {(r["board"], r["id"]): r for r in gate.evaluate_all(snapshot(events), NOW)}
    wrong = [(e["event_id"], e["expected_outcome"], e["reason"], e["expected_flags"],
              got[(e["board"], e["id"])]["outcome"], got[(e["board"], e["id"])]["reason"],
              got[(e["board"], e["id"])]["flags"])
             for e in events
             if (got[(e["board"], e["id"])]["outcome"], got[(e["board"], e["id"])]["reason"],
                 got[(e["board"], e["id"])]["flags"]) != (e["expected_outcome"], e["reason"], e["expected_flags"])]
    assert wrong == []


def test_held_out_results_file_is_consistent_with_the_frozen_cases():
    import json as _json
    res = _json.loads((EVAL / "held_out" / "results.json").read_text())
    assert res["frozen_check"]["files_verified"] == 10 and res["total"] == 10
    assert res["clock"]["gate_now"] == NOW
    assert {c["event_id"] for c in res["cases"]} == {e["event_id"] for e in load("held_out")}
