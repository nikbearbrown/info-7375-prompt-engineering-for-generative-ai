import hashlib
import json

from js4 import fresh_not_true as fnt

CREATED = "2026-12-01T00:00:00+00:00"


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def test_seeded_state_comes_from_the_saved_js2_responses():
    s = fnt.build_seeded_state(created_at=CREATED)
    assert s["kind"] == "HISTORICAL_SEEDED_STATE" and "SEEDED" in s
    assert "version" not in s                       # not a memory version
    assert s["created_at"] == CREATED               # real creation time, not backdated
    assert s["observed_at"] == {"databricks": "2026-11-06T19:10:45Z", "stripe": "2026-11-06T19:10:46Z",
                                "spotify": "2026-11-06T19:10:46Z"}
    assert len(s["postings"]) == 47
    assert all(p["status"] == "live" and p["source"]["original_sha256"] for p in s["postings"])


def test_diff_shows_the_12_postings_gone_since_the_snapshot(tmp_path):
    r = fnt.run(created_at=CREATED, seeded_path=tmp_path / "s.json", report_path=tmp_path / "r.md")
    gone_on_30th = {(x["board"], x["id"]) for x in json.loads(fnt.LIVENESS.read_text())["results"]
                    if x["status"] == "gone"}
    assert set(r["gone"]) == gone_on_30th and len(gone_on_30th) == 12
    assert r["counts"]["unchanged"] == 35 and r["counts"]["newly_live"] == 0
    assert r["example"] == ("databricks", "7647369002")
    text = (tmp_path / "r.md").read_text()
    assert "SEEDED historical state" in text and "not a memory version" in text


def test_demo_does_not_modify_memory_versions(tmp_path):
    before = (sha(fnt.MEMORY_V1), sha(fnt.MEMORY_V2))
    r = fnt.run(created_at=CREATED, seeded_path=tmp_path / "s.json", report_path=tmp_path / "r.md")
    assert r["memory_unchanged"]
    assert (sha(fnt.MEMORY_V1), sha(fnt.MEMORY_V2)) == before
    assert json.loads(fnt.MEMORY_V1.read_text())["version"] == 1


def test_committed_demo_output_matches_a_fresh_run(tmp_path):
    """The committed FRESH_NOT_TRUE.md is what the code produces, apart from created_at."""
    committed = json.loads(fnt.SEEDED.read_text())
    fnt.run(created_at=committed["created_at"], seeded_path=tmp_path / "s.json", report_path=tmp_path / "r.md")
    assert (tmp_path / "s.json").read_text() == fnt.SEEDED.read_text()
    assert (tmp_path / "r.md").read_text() == fnt.REPORT.read_text()
