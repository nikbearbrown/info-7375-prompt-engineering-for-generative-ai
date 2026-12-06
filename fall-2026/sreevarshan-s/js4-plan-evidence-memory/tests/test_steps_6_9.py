import json
import threading

import pytest

from js4 import run_2, run_report, stale_write_demo, trigger_premortem
from js4.memory import read_memory, write_memory
from js4.workers import append_notes, worker_a, worker_b

pytestmark = pytest.mark.skipif(not trigger_premortem.REPO.joinpath("output", "liveness_results.json").exists(),
                                reason="committed run outputs not present")


def liveness(*rows):
    return {"run": {"started_at": "2026-11-30T16:59:42+00:00"},
            "results": [{"board": b, "id": i, "title": t, "status": s, "checked_at": "2026-11-30T17:00:00+00:00",
                         "check_url": f"https://api/{i}"} for b, i, t, s in rows]}


ROWS = [("spotify", "a", "Data Engineer", "live"), ("databricks", "1", "Senior SWE", "gone"),
        ("stripe", "2", "Data Scientist", "gone"), ("spotify", "b", "ML Engineer", "live")]


@pytest.fixture
def v1(tmp_path):
    lv = tmp_path / "liveness_results.json"
    lv.write_text(json.dumps(liveness(*ROWS)))
    mem = tmp_path / "memory.json"
    write_memory(json.loads(lv.read_text()), "run_1", mem)
    return tmp_path, lv, mem


# ---------- Step 6: run report ----------

def test_verification_rows_parse_real_report():
    rows, planted = run_report.verification_rows(run_report.VERIFICATION.read_text())
    assert len(rows) == 10 and planted == "caught"
    assert {r["check_type"] for r in rows} == {"cross_check", "trace_check"}


def test_pick_gone_requires_shortlist_membership():
    lv = liveness(*ROWS)
    assert run_report.pick_gone(lv, {"postings": [{"board": "stripe", "id": 2}]})["id"] == "2"
    with pytest.raises(LookupError):
        run_report.pick_gone(lv, {"postings": [{"board": "spotify", "id": "a"}]})


def test_js2_fetch_time_from_raw_filename():
    assert run_report.js2_fetch_time("databricks") == "2026-11-06T19:10:45Z"


def test_real_run_report_has_required_sections():
    text = run_report.REPORT.read_text()
    for heading in ("# Run report — run_1", "## Top 5 by score", "## Seniority flags",
                    "## Verification", "## Fresh is not true", "## Memory"):
        assert heading in text
    assert ("This posting was in the JS3 shortlist as live on 2026-11-06. It returned 404 on 2026-11-30. "
            "Memory source: liveness_results.json run_1.") in text
    assert "**caught**" in text


# ---------- Step 7: run_2 ----------

def test_run_2_same_data_all_unchanged_and_planted_change_detected(v1):
    tmp, lv, mem = v1
    r = run_2.run(lv, mem, tmp / "memory_v2.json", tmp / "diff.md")
    assert (r["old_version"], r["new_version"]) == (1, 2)
    assert r["same_data"]["unchanged"] == 4 and sum(r["same_data"].values()) == 4
    assert r["planted"]["newly_live"] == 1 and r["planted"]["unchanged"] == 3
    on_disk = read_memory(mem)
    assert on_disk["version"] == 2 and "PLANTED" not in on_disk          # planted copy never written
    assert all(p["status"] != "live" for p in on_disk["postings"] if p["id"] in ("1", "2"))
    assert all("SEEDED" in p["source"]["file"] for p in on_disk["postings"])
    assert json.loads((tmp / "memory_v2.json").read_text()) == on_disk
    assert "SEEDED" in (tmp / "diff.md").read_text()


def test_run_2_twice_is_rejected_as_stale(v1):
    tmp, lv, mem = v1
    run_2.run(lv, mem, tmp / "m2.json", tmp / "d.md")
    before = mem.read_bytes()
    r = run_2.run(lv, mem, tmp / "m2.json", tmp / "d.md")
    assert (r["status"], r["expected_version"], r["actual_version"]) == ("stopped", 1, 2)
    assert mem.read_bytes() == before


# ---------- Step 8: stale write demo ----------

def test_stale_write_demo_rejects_and_leaves_file_unchanged(v1):
    tmp, lv, mem = v1
    run_2.run(lv, mem, tmp / "m2.json", tmp / "d.md")
    out = stale_write_demo.run(mem, lv, tmp / "stale.txt")
    assert out["result"] == "StaleWriteError raised"
    assert (out["error_expected_version"], out["error_actual_version"]) == (1, 2)
    assert out["file_unchanged"] and out["version_after"] == 2
    assert "memory.json unchanged: True" in (tmp / "stale.txt").read_text()


def test_stale_write_demo_needs_version_2(v1):
    tmp, lv, mem = v1
    with pytest.raises(SystemExit):
        stale_write_demo.run(mem, lv, tmp / "stale.txt")


# ---------- Step 9: premortem ----------

def _posts():
    return [{"board": "spotify", "id": str(i), "title": t, "passed": True, "reason": "title_and_topic",
             "description_available": True} for i, t in enumerate(["Data Engineer", "Senior ML Engineer", "Data Scientist"])]


def _mem(posts):
    return {"version": 1, "run_label": "run_1",
            "postings": [{**{k: p[k] for k in ("board", "id", "title")}, "status": "live",
                          "checked_at": None, "source": {}} for p in posts]}


def test_unlocked_append_loses_one_workers_notes(tmp_path):
    posts = _posts()
    r = trigger_premortem._race(tmp_path / "n.json", worker_a(posts, _mem(posts)), worker_b(posts, _mem(posts)),
                                locked=False)
    assert r["worker_a_survived"] != r["worker_b_survived"]        # exactly one survived


def test_locked_append_keeps_both_workers_notes(tmp_path):
    posts = _posts()
    r = trigger_premortem._race(tmp_path / "n.json", worker_a(posts, _mem(posts)), worker_b(posts, _mem(posts)),
                                locked=True)
    assert r["worker_a_survived"] and r["worker_b_survived"]


def test_many_concurrent_locked_appends_lose_nothing(tmp_path):
    path = tmp_path / "notes.json"
    path.write_text(json.dumps({"notes": []}))
    threads = [threading.Thread(target=append_notes, args=(path, [{"worker": f"w{i}", "n": j} for j in range(5)]))
               for i in range(10)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert len(json.loads(path.read_text())["notes"]) == 50


def test_premortem_document_and_result_exist():
    out = trigger_premortem.REPO / "output"
    assert (out / "PREMORTEM.md").read_text().startswith("# PREMORTEM — Two Workers, One Notes File")
    result = (out / "premortem_result.txt").read_text()
    assert "the failure happened" in result and "both workers' notes survived" in result
