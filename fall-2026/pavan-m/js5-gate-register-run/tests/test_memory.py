
import json
import pytest
from agent.memory import migrate, observe, write_state, SuspiciousBoard, StaleWrite


def live_state(ids):
    return migrate({"seen_ids": list(ids)}, "greenhouse:gleanwork", "migrated from JS3 state (Nov 25), run unknown")


def test_migrate_marks_ids_live_with_provenance_label():
    s = live_state(["a", "b"])
    assert s["version"] == 1
    assert set(s["postings"]) == {"a", "b"}
    assert all(p["status"] == "live" for p in s["postings"].values())
    assert "migrated" in s["postings"]["a"]["source"]["label"]


def test_observe_finds_new_gone_and_still():
    s = live_state(["a", "b", "c"])
    proposed, diff = observe(s, "greenhouse:gleanwork", "run-2", "out/runs/run-2/raw/g.json", {"b", "c", "d"})
    assert diff["new"] == {"d"} and diff["gone"] == {"a"} and diff["still"] == {"b", "c"}
    assert proposed["postings"]["a"]["status"] == "gone"
    assert proposed["postings"]["d"]["status"] == "live"


def test_gone_posting_keeps_its_old_last_seen():
    s = live_state(["a", "b"])
    old_last_seen = s["postings"]["a"]["last_seen_run"]
    proposed, _ = observe(s, "greenhouse:gleanwork", "run-2", "raw.json", {"b"})
    assert proposed["postings"]["a"]["last_seen_run"] == old_last_seen


def test_new_posting_is_labelled_with_its_source():
    s = live_state(["a"])
    proposed, _ = observe(s, "greenhouse:gleanwork", "run-2", "out/runs/run-2/raw/g.json", {"a", "d"})
    src = proposed["postings"]["d"]["source"]
    assert src["run"] == "run-2" and src["raw_file"] == "out/runs/run-2/raw/g.json"


def test_int_and_string_ids_are_the_same_posting():
    s = live_state(["1", "2"])
    _, diff = observe(s, "greenhouse:gleanwork", "run-2", "raw.json", {1, 2})
    assert diff["new"] == set() and diff["gone"] == set()


def test_empty_board_is_refused():
    s = live_state(["a", "b"])
    with pytest.raises(SuspiciousBoard):
        observe(s, "greenhouse:gleanwork", "run-2", "raw.json", set())


def test_drop_of_more_than_half_is_refused():
    s = live_state([str(i) for i in range(10)])
    with pytest.raises(SuspiciousBoard):
        observe(s, "greenhouse:gleanwork", "run-2", "raw.json", {"0", "1", "2", "3"})


def test_stale_write_is_rejected_and_file_unchanged(tmp_path):
    path = tmp_path / "state.json"
    path.write_text(json.dumps(live_state(["a"])))                 # version 1 on disk
    proposed, _ = observe(live_state(["a"]), "greenhouse:gleanwork", "run-2", "raw.json", {"a", "b"})
    write_state(path, proposed, expected_version=1)                 # becomes version 2
    assert json.loads(path.read_text())["version"] == 2
    with pytest.raises(StaleWrite):
        write_state(path, proposed, expected_version=1)     # stale: file is now 2
    assert json.loads(path.read_text())["version"] == 2
