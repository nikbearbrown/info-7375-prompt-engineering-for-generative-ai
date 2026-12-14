"""Schema and join rules on the bundled inputs, and that the rules catch broken bundles."""
import json
from collections import Counter
from pathlib import Path

import pytest

from js5 import bundle_inputs as bi

REPO = Path(__file__).resolve().parents[1]


def _files() -> dict[str, bytes]:
    return {p.relative_to(REPO).as_posix(): p.read_bytes()
            for p in (REPO / "inputs").rglob("*") if p.is_file()}


def _load(path):
    return json.loads((REPO / path).read_text(encoding="utf-8"))


def test_real_bundle_has_no_schema_problems():
    assert bi.schema_problems(_files()) == []


def test_47_postings_14_19_14_on_three_boards():
    fr = _load("inputs/js3/filter_results_passed.json")
    assert {b: len(v) for b, v in fr.items()} == {"databricks": 14, "stripe": 19, "spotify": 14}
    assert all(r["passed"] is True for rows in fr.values() for r in rows)


def test_claim_labels_have_exactly_the_six_claims_with_valid_labels():
    cl = _load("inputs/js3/claim_labels.json")
    assert cl["claims_included"] == list(bi.CLAIMS)
    assert len(cl["postings"]) == 47
    for p in cl["postings"]:
        assert set(p["claims"]) == set(bi.CLAIMS)
        for c in p["claims"].values():
            assert set(c) == bi.CLAIM_FIELDS
            assert c["my_label"] in bi.LABELS


def test_claim_labels_keep_source_attribution():
    src = _load("inputs/js3/claim_labels.json")["source"]
    assert src["file"] == "eng_job_3/output/shortlist_packet.json"
    assert src["status"].startswith("Reviewed by Sreevarshan on 2026-11-24.")


def test_known_label_counts_are_preserved():
    # Counts from the JS3 packet's own summary table (eng_job_3/output/shortlist_packet.md),
    # which was produced before JS5 and is not read by this test.
    cl = _load("inputs/js3/claim_labels.json")
    counts = {c: Counter(p["claims"][c]["my_label"] for p in cl["postings"]) for c in bi.CLAIMS}
    assert counts["role_type"] == {"supported": 42, "insufficient": 5}
    assert counts["us_location"] == {"supported": 25, "contradicted": 20, "insufficient": 2}
    assert counts["early_career_level"] == {"supported": 6, "contradicted": 24, "insufficient": 17}
    assert counts["regular_role"] == {"supported": 14, "contradicted": 6, "insufficient": 27}
    assert counts["offers_sponsorship"] == {"insufficient": 47}
    assert counts["no_clearance"] == {"insufficient": 47}


def test_every_source_joins_on_board_and_id():
    keys = {(b, str(r["id"])) for b, rows in _load("inputs/js3/filter_results_passed.json").items()
            for r in rows}
    labels = {(p["board"], str(p["id"])) for p in _load("inputs/js3/claim_labels.json")["postings"]}
    live = {(r["board"], str(r["id"])) for r in _load("inputs/js4/liveness_results.json")["results"]}
    raw = set()
    for board, (ats, name) in bi.RAW_FILES.items():
        data = _load(f"inputs/js2_raw/{name}")
        recs = data["jobs"] if ats == "greenhouse" else data
        raw |= {(board, str(r["id"])) for r in recs}
    assert len(keys) == 47
    assert keys == labels == live == raw


def test_liveness_copy_is_the_2026_11_30_run():
    lv = _load("inputs/js4/liveness_results.json")
    assert lv["run"]["started_at"] == "2026-11-30T16:59:42+00:00"
    assert Counter(r["status"] for r in lv["results"]) == {"live": 35, "gone": 12}


def _mutate(path, fn):
    files = _files()
    obj = json.loads(files[path])
    fn(obj)
    files[path] = json.dumps(obj).encode()
    return bi.schema_problems(files)


@pytest.mark.parametrize("path,fn,expect", [
    ("inputs/js3/claim_labels.json", lambda o: o["postings"][0]["claims"].pop("no_clearance"), "claims are"),
    ("inputs/js3/claim_labels.json", lambda o: o["postings"][0]["claims"]["role_type"].update(my_label="maybe"), "label 'maybe'"),
    ("inputs/js3/claim_labels.json", lambda o: o["postings"].append(o["postings"][0]), "duplicate posting"),
    ("inputs/js3/claim_labels.json", lambda o: o["postings"].pop(), "postings differ"),
    ("inputs/js3/claim_labels.json", lambda o: o["source"].update(status=""), "source attribution missing"),
    ("inputs/js3/claim_labels.json", lambda o: o["postings"][0].update(source_url="http://x"), "not https"),
    ("inputs/js3/claim_labels.json", lambda o: o["postings"][0]["claims"].update(asks_python={}), "claims are"),
    ("inputs/js4/liveness_results.json", lambda o: o["results"].pop(), "do not match"),
    ("inputs/js4/liveness_results.json", lambda o: o["results"][0].update(status="maybe"), "unknown status"),
    ("inputs/js4/liveness_results.json", lambda o: o["run"].pop("started_at"), "started_at missing"),
    ("inputs/js3/filter_results_passed.json", lambda o: o.update(acme=[]), "boards are not exactly"),
    ("inputs/js3/filter_results_passed.json", lambda o: o["stripe"][0].update(passed=False), "is not passed"),
    ("inputs/candidate_scope.json", lambda o: o.update(fictional=False), "not marked as the fictional"),
    ("inputs/candidate_scope.json", lambda o: o.update(location="Boston, MA"), "fields are"),
])
def test_schema_rules_catch_broken_bundles(path, fn, expect):
    problems = _mutate(path, fn)
    assert any(expect in p for p in problems), problems


def test_raw_file_with_missing_record_is_caught():
    name = bi.RAW_FILES["spotify"][1]
    problems = _mutate(f"inputs/js2_raw/{name}", lambda o: o.pop())
    assert any("ids differ" in p for p in problems)


def test_invalid_json_is_reported_not_raised():
    files = _files()
    files["inputs/js3/claim_labels.json"] = b"{not json"
    assert any("not valid JSON" in p for p in bi.schema_problems(files))
