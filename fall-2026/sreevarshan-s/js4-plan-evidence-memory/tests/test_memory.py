import json
import threading

import pytest

from js4 import memory as mem
from js4.memory import (MemoryFormatError, StaleWriteError, diff_memory, read_memory,
                        write_memory)

NOW = "2026-11-30T17:00:00+00:00"


def entry(id_, status, board="databricks", checked_at="2026-11-30T16:59:43+00:00"):
    return {"id": str(id_), "board": board, "title": f"Job {id_}", "url": f"https://x/{id_}",
            "status": status, "http_code": {"live": 200, "gone": 404}.get(status),
            "checked_at": None if status == "unchecked" else checked_at}


def liveness(*entries, started_at="2026-11-30T16:59:42+00:00"):
    return {"run": {"started_at": started_at}, "results": list(entries)}


def write(data, label, path, expected=None):
    return write_memory(data, label, path, expected, now=lambda: NOW)


def by_id(items):
    return {(i["board"], i["id"]): i for i in items}


@pytest.fixture
def path(tmp_path):
    return tmp_path / "memory.json"


# ---------- versioning ----------

def test_first_write_creates_version_1(path):
    m = write(liveness(entry(1, "live")), "run_1", path)
    assert m["version"] == 1
    on_disk = read_memory(path)
    assert on_disk == m
    assert (on_disk["run_label"], on_disk["written_at"]) == ("run_1", NOW)


def test_second_write_with_correct_expected_version_creates_version_2(path):
    write(liveness(entry(1, "live")), "run_1", path)
    m = write(liveness(entry(1, "gone")), "run_2", path, expected=1)
    assert m["version"] == 2
    assert read_memory(path)["version"] == 2
    assert read_memory(path)["postings"][0]["status"] == "gone"


def test_versions_keep_counting(path):
    write(liveness(entry(1, "live")), "run_1", path)
    for v in range(1, 5):
        assert write(liveness(entry(1, "live")), f"run_{v + 1}", path, expected=v)["version"] == v + 1


@pytest.mark.parametrize("expected", [2, 3, 99])
def test_wrong_expected_version_raises_and_writes_nothing(path, expected):
    write(liveness(entry(1, "live")), "run_1", path)
    before = path.read_bytes()
    with pytest.raises(StaleWriteError):
        write(liveness(entry(1, "gone")), "run_2", path, expected=expected)
    assert path.read_bytes() == before
    assert not path.with_name("memory.json.tmp").exists()


def test_stale_write_error_includes_both_versions(path):
    write(liveness(entry(1, "live")), "run_1", path)
    write(liveness(entry(1, "live")), "run_2", path, expected=1)   # disk is now at 2
    with pytest.raises(StaleWriteError) as exc:
        write(liveness(entry(1, "gone")), "run_3", path, expected=1)
    assert (exc.value.expected_version, exc.value.actual_version) == (1, 2)
    assert "expected version 1" in str(exc.value) and "version 2" in str(exc.value)


def test_expected_none_when_file_exists_is_stale(path):
    """A writer that never read memory.json cannot overwrite it."""
    write(liveness(entry(1, "live")), "run_1", path)
    before = path.read_bytes()
    with pytest.raises(StaleWriteError) as exc:
        write(liveness(entry(1, "gone")), "run_2", path, expected=None)
    assert (exc.value.expected_version, exc.value.actual_version) == (None, 1)
    assert path.read_bytes() == before


def test_expected_version_but_no_file_is_stale(path):
    with pytest.raises(StaleWriteError) as exc:
        write(liveness(entry(1, "live")), "run_2", path, expected=1)
    assert (exc.value.expected_version, exc.value.actual_version) == (1, None)
    assert not path.exists()


def test_two_writers_with_same_expected_version_only_one_wins(path):
    write(liveness(entry(1, "live")), "run_1", path)
    outcomes = []

    def writer(label):
        try:
            write(liveness(entry(1, "gone")), label, path, expected=1)
            outcomes.append("ok")
        except StaleWriteError:
            outcomes.append("stale")

    threads = [threading.Thread(target=writer, args=(f"run_{i}",)) for i in range(2, 10)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert sorted(outcomes) == ["ok"] + ["stale"] * 7
    assert read_memory(path)["version"] == 2


def test_corrupt_memory_on_disk_is_not_overwritten(path):
    path.write_text("{not json")
    with pytest.raises(MemoryFormatError):
        write(liveness(entry(1, "live")), "run_2", path, expected=1)
    assert path.read_text() == "{not json"


@pytest.mark.parametrize("bad", [
    {"results": "nope"},
    {"results": [{"id": 1}]},
    {"results": [entry(1, "maybe")]},
    {"results": [entry(1, "live"), entry(1, "gone")]},   # duplicate board + id
    [],
])
def test_bad_liveness_input_writes_nothing(path, bad):
    with pytest.raises(MemoryFormatError):
        write(bad, "run_1", path)
    assert not path.exists()


@pytest.mark.parametrize("label", ["run_0", "run1", "Run_1", "", None, "run_1 "])
def test_bad_run_label_rejected(path, label):
    with pytest.raises(ValueError):
        write(liveness(entry(1, "live")), label, path)
    assert not path.exists()


# ---------- schema and source ----------

def test_every_posting_has_source_after_write(path):
    data = liveness(entry(1, "live"), entry(2, "gone", "stripe"), entry("u", "unchecked", "spotify"))
    m = write(data, "run_1", path)
    assert len(m["postings"]) == 3
    for p in read_memory(path)["postings"]:
        assert set(p) == {"id", "board", "title", "status", "checked_at", "source"}
        assert p["source"] == {"file": "output/liveness_results.json", "run_label": "run_1",
                               "run_started_at": "2026-11-30T16:59:42+00:00",
                               "checked_at": p["checked_at"]}


def test_source_is_relabelled_on_each_run(path):
    write(liveness(entry(1, "live")), "run_1", path)
    m = write(liveness(entry(1, "live", checked_at="2026-12-01T09:00:00+00:00"),
                       started_at="2026-12-01T08:59:59+00:00"), "run_2", path, expected=1)
    src = m["postings"][0]["source"]
    assert (src["run_label"], src["checked_at"], src["run_started_at"]) == (
        "run_2", "2026-12-01T09:00:00+00:00", "2026-12-01T08:59:59+00:00")


def test_provenance_covers_every_field(path):
    m = write(liveness(entry(1, "live")), "run_1", path)
    top = {"version", "written_at", "run_label"}
    posting = {f"postings[].{f}" for f in ("id", "board", "title", "status", "checked_at", "source")}
    assert set(m["provenance"]) == top | posting
    assert all(isinstance(v, str) and v for v in m["provenance"].values())


# ---------- diff ----------

@pytest.fixture
def two_versions(path):
    old = write(liveness(entry(1, "live"), entry(2, "live"), entry(3, "gone"), entry(4, "error"),
                         entry(5, "unchecked"), entry(6, "live"), entry(7, "live"), entry(8, "live"),
                         entry(9, "gone")), "run_1", path)
    new = write(liveness(entry(1, "live"), entry(2, "gone"), entry(3, "live"), entry(4, "live"),
                         entry(5, "live"), entry(6, "error"), entry(7, "unchecked"), entry(9, "gone"),
                         entry(10, "live"), entry(1, "live", board="stripe")), "run_2", path, expected=1)
    return old, new, diff_memory(old, new)


def test_diff_newly_gone(two_versions):
    _, _, d = two_versions
    assert by_id(d["newly_gone"]).keys() == {("databricks", "2"), ("databricks", "6")}
    assert by_id(d["newly_gone"])[("databricks", "6")]["status"] == "error"
    assert all(x["old_status"] == "live" for x in d["newly_gone"])


def test_diff_newly_live(two_versions):
    _, _, d = two_versions
    got = by_id(d["newly_live"])
    assert got.keys() == {("databricks", "3"), ("databricks", "4"), ("databricks", "5")}
    assert {x["old_status"] for x in d["newly_live"]} == {"gone", "error", "unchecked"}


def test_diff_unchanged(two_versions):
    _, _, d = two_versions
    assert by_id(d["unchanged"]).keys() == {("databricks", "1"), ("databricks", "9")}


def test_diff_new_postings(two_versions):
    _, _, d = two_versions
    # stripe 1 is new even though databricks 1 existed: postings match on (board, id)
    assert by_id(d["new_postings"]).keys() == {("databricks", "10"), ("stripe", "1")}


def test_diff_removed_postings(two_versions):
    _, _, d = two_versions
    assert by_id(d["removed_postings"]).keys() == {("databricks", "8")}


def test_diff_accounts_for_every_posting(two_versions):
    old, new, d = two_versions
    # live -> unchecked is neither newly_gone nor unchanged; it must still appear somewhere.
    assert by_id(d["other_changes"]).keys() == {("databricks", "7")}
    in_new = sum(len(d[k]) for k in ("newly_live", "newly_gone", "unchanged", "other_changes", "new_postings"))
    assert in_new == len(new["postings"])
    assert (d["from_version"], d["to_version"]) == (1, 2)


def test_diff_of_identical_memories_is_all_unchanged(path):
    m = write(liveness(entry(1, "live"), entry(2, "gone")), "run_1", path)
    d = diff_memory(m, m)
    assert len(d["unchanged"]) == 2
    assert not any(d[k] for k in ("newly_live", "newly_gone", "other_changes", "new_postings", "removed_postings"))


# ---------- real Step 2 output (read only) ----------

REAL = mem.REPO / "output" / "liveness_results.json"


@pytest.mark.skipif(not REAL.exists(), reason="no committed liveness results")
def test_real_liveness_results_make_valid_memory(path):
    before = REAL.read_bytes()
    m = write(json.loads(before), "run_1", path)
    assert m["version"] == 1
    assert len(m["postings"]) == 47
    counts = {s: sum(p["status"] == s for p in m["postings"]) for s in mem.STATUSES}
    assert counts == {"live": 35, "gone": 12, "error": 0, "unchecked": 0}
    assert REAL.read_bytes() == before
