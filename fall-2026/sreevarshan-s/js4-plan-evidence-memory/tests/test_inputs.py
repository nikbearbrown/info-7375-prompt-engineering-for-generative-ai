"""The bundled inputs in inputs/ are complete, unmodified subsets, checked without the originals.

These tests use only files inside the repository, so they run from a clean extraction.
Re-deriving the bundle from the JS2/JS3 originals is a separate command
(python3 -m js4.bundle_inputs --check), because the originals are not shipped.
"""
import hashlib
import json

from js4 import load_postings as lp
from js4 import run_report, workers

MANIFEST = json.loads((lp.INPUTS / "MANIFEST.json").read_text())


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def test_every_bundled_file_matches_its_manifest_hash():
    assert len(MANIFEST["files"]) == 6
    for f in MANIFEST["files"]:
        assert sha(lp.REPO / f["bundled"]) == f["bundled_sha256"], f["bundled"]


def test_code_reads_only_bundled_inputs():
    bundled = {str(lp.REPO / f["bundled"]) for f in MANIFEST["files"]}
    used = {str(lp.FILTER_RESULTS), str(workers.JS3_SCORER), str(run_report.SHORTLIST)}
    used |= {str(path) for _, path in lp.SOURCES.values()}
    assert used == bundled


def test_scorer_is_the_exact_file_used_in_run_1():
    """Byte-for-byte copy of JS3's scorer, and the same file whose hash run_1's notes recorded."""
    entry = next(f for f in MANIFEST["files"] if f["bundled"] == "inputs/js3/scorer.py")
    assert entry["bundled_sha256"] == entry["original_sha256"]
    notes = json.loads((lp.REPO / "output" / "notes.json").read_text())["notes"]
    recorded = {n["source"]["sha256"] for n in notes if n["worker"] == "worker_a"}
    assert recorded == {sha(workers.JS3_SCORER)}


def test_filter_subset_holds_exactly_the_47_passed_rows():
    data = json.loads(lp.FILTER_RESULTS.read_text())
    assert {b: len(rows) for b, rows in data.items()} == {"databricks": 14, "stripe": 19, "spotify": 14}
    assert all(r["passed"] is True for rows in data.values() for r in rows)


def test_raw_subsets_hold_one_record_per_passed_posting():
    passed = {b: {str(r["id"]) for r in rows}
              for b, rows in json.loads(lp.FILTER_RESULTS.read_text()).items()}
    for board, (ats, path) in lp.SOURCES.items():
        raw = json.loads(path.read_text())
        jobs = raw["jobs"] if ats == "greenhouse" else raw
        assert {str(j["id"]) for j in jobs} == passed[board]
        assert len(jobs) == len(passed[board])


def test_raw_subsets_keep_original_filenames_and_fetch_times():
    assert run_report.js2_fetch_time("databricks") == "2026-11-06T19:10:45Z"
    assert run_report.js2_fetch_time("stripe") == "2026-11-06T19:10:46Z"
    assert run_report.js2_fetch_time("spotify") == "2026-11-06T19:10:46Z"


def test_shortlist_subset_has_no_persona():
    data = json.loads(run_report.SHORTLIST.read_text())
    assert set(data) == {"postings"}
    assert len(data["postings"]) == 47
    assert all(set(p) == {"n", "board", "id", "title"} for p in data["postings"])
