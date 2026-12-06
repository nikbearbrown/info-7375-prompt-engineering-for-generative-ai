"""Memory store (PLAN §6) and the event vocabulary (Δ1 as modified by Aditya, Δ2). Written before js4/ exists."""
import json

import pytest

from tests.helpers import REAL, ROOT, ashby_capture, gh_capture, gh_job

from js4 import captures, memory, observe  # noqa: E402  (fails at the tests-first commit: no js4 yet)

T1, T2, T3 = "2026-10-01T00:00:00Z", "2026-10-02T00:00:00Z", "2026-10-03T00:00:00Z"


def ingest(state, root, rel, prev_ashby=None):
    cap = captures.load_file(root, rel)
    obs = observe.observe(cap, previous_ashby_count=prev_ashby)
    return memory.ingest_board(state, obs, cap, ingest_mode="replay", ingested_utc="2026-12-06T00:00:00Z")


def names(events, key=None):
    return [e["e"] for e in events if key is None or e["posting"] == key]


# ---------------------------------------------------------------- the store

def test_empty_directory_is_version_zero(tmp_path):
    n, state = memory.VersionedStore(tmp_path / "m").head()
    assert n == 0 and state is None


def test_stale_write_rejected_and_accepted_version_untouched(tmp_path):
    store = memory.VersionedStore(tmp_path / "m")
    assert store.write(memory.empty_state(), based_on=0, writer="W-GH", label="t") == 1
    v1 = (tmp_path / "m" / "versions" / "seen.v0001.json").read_bytes()
    with pytest.raises(memory.StaleWrite) as e:
        store.write(memory.empty_state(), based_on=0, writer="W-AB", label="t")
    assert (e.value.based_on, e.value.current) == (0, 1)
    assert (tmp_path / "m" / "versions" / "seen.v0001.json").read_bytes() == v1
    rej = store.rejections()
    assert len(rej) == 1 and rej[0]["writer"] == "W-AB" and rej[0]["based_on"] == 0 and rej[0]["current"] == 1


def test_chain_tampering_and_gaps_are_errors_never_resets(tmp_path):
    store = memory.VersionedStore(tmp_path / "m")
    store.write(memory.empty_state(), based_on=0, writer="W-GH", label="t")
    store.write(memory.empty_state(), based_on=1, writer="W-GH", label="t")
    p1 = tmp_path / "m" / "versions" / "seen.v0001.json"
    p1.write_text(p1.read_text().replace('"label":"t"', '"label":"x"'))
    with pytest.raises(memory.MemoryCorrupt):
        store.head()
    p1.unlink()
    with pytest.raises(memory.MemoryCorrupt):
        store.head()


def test_malformed_version_is_an_error(tmp_path):
    d = tmp_path / "m" / "versions"
    d.mkdir(parents=True)
    (d / "seen.v0001.json").write_text("{not json")
    with pytest.raises(memory.MemoryCorrupt):
        memory.VersionedStore(tmp_path / "m").head()


def test_fact_without_source_is_refused():
    with pytest.raises(memory.FactWithoutSource):
        memory.put_fact({"facts": {}}, "location", {"v": "Boston"})
    with pytest.raises(memory.FactWithoutSource):
        memory.put_fact({"facts": {}}, "location", {"v": "Boston", "src": [None, "/jobs/0"]})


def test_notes_become_memory_only_when_a_version_accepts_them(tmp_path):
    store = memory.VersionedStore(tmp_path / "m")
    a = store.append_note({"watcher": "W-AB", "based_on_version": 0, "attempt": 1, "kind": "k", "data": {}})
    b = store.append_note({"watcher": "W-AB", "based_on_version": 0, "attempt": 2, "kind": "k", "data": {}})
    store.write(memory.empty_state(), based_on=0, writer="W-AB", label="t", accepted_notes=[b])
    _, head = store.head()
    assert head["accepted_notes"] == [b] and a != b
    assert [n["note_id"] for n in store.notes()] == [a, b]


# ---------------------------------------------------------------- events (Δ1 / Δ2)

def test_board_first_capture_gives_only_first_observed_with_flag(tmp_path):
    rel = gh_capture(tmp_path, "a", [1, 2], T1)
    st = memory.empty_state()
    ev = ingest(st, tmp_path, rel)
    assert names(ev) == ["first_observed_by_watch", "first_observed_by_watch"]
    assert all(e["board_first_capture"] is True and e["at"] == T1 for e in ev)


def test_first_observed_when_no_earlier_positive_observation(tmp_path):
    """Aditya's rule: absent on day 1, present on day 2, no earlier positive observation -> first observed day 2,
    whatever the employer's historical first_published says."""
    st = memory.empty_state()
    ingest(st, tmp_path, gh_capture(tmp_path, "a", [1], T1))
    old = gh_job(2, first_published="2023-09-01T07:35:12-04:00")
    ev = ingest(st, tmp_path, gh_capture(tmp_path, "b", None, T2, jobs=[gh_job(1), old]))
    key = "greenhouse:testboard:2"
    assert names(ev, key) == ["first_observed_by_watch"]
    e = [x for x in ev if x["posting"] == key][0]
    assert e["board_first_capture"] is False and e["at"] == T2
    assert st["postings"][key]["facts"]["first_published"]["v"] == "2023-09-01T07:35:12-04:00"


def test_relisted_requires_present_then_verified_absence_then_present(tmp_path):
    st = memory.empty_state()
    ingest(st, tmp_path, gh_capture(tmp_path, "a", [1, 2], T1))
    ev2 = ingest(st, tmp_path, gh_capture(tmp_path, "b", [2], T2))
    ev3 = ingest(st, tmp_path, gh_capture(tmp_path, "c", [1, 2], T3))
    k = "greenhouse:testboard:1"
    assert names(ev2, k) == ["absent_from_verified_complete_board"]
    assert names(ev3, k) == ["relisted_on_board"]
    r = [e for e in ev3 if e["posting"] == k][0]
    assert len(r["sequence"]) == 3  # the three captures: present, absent (verified), present


def test_not_observed_then_present_is_not_relisted(tmp_path):
    st = memory.empty_state()
    ingest(st, tmp_path, ashby_capture(tmp_path, "a", ["x", "y", "z", "w", "v"], T1))
    ev2 = ingest(st, tmp_path, ashby_capture(tmp_path, "b", ["y", "z", "w", "v"], T2), prev_ashby=5)
    ev3 = ingest(st, tmp_path, ashby_capture(tmp_path, "c", ["x", "y", "z", "w", "v"], T3), prev_ashby=4)
    k = "ashby:testashby:x"
    assert names(ev2, k) == ["not_observed_in_response"]
    assert "relisted_on_board" not in names(ev3, k)
    assert memory.latest_board_observation(st, k)["kind"] == "present"


def test_ashby_first_capture_establishes_positive_membership_only(tmp_path):
    st = memory.empty_state()
    rel = ashby_capture(tmp_path, "a", ["x"], T1)
    cap = captures.load_file(tmp_path, rel)
    obs = observe.observe(cap)
    assert obs["completeness"] == "unverifiable"
    memory.ingest_board(st, obs, cap, ingest_mode="replay", ingested_utc="2026-12-06T00:00:00Z")
    assert memory.latest_board_observation(st, "ashby:testashby:x")["kind"] == "present"
    assert memory.describe_observation(st, "ashby:testashby:x").startswith("observed present")


def test_inconsistent_board_records_no_negative_observation(tmp_path):
    st = memory.empty_state()
    ingest(st, tmp_path, gh_capture(tmp_path, "a", [1, 2], T1))
    ev = ingest(st, tmp_path, gh_capture(tmp_path, "b", [2], T2, meta_total=5))  # meta.total 5 != 1 job
    assert "absent_from_verified_complete_board" not in names(ev)
    assert memory.latest_board_observation(st, "greenhouse:testboard:1")["kind"] == "present"


def test_ashby_below_sanity_floor_records_no_negative_observation(tmp_path):
    st = memory.empty_state()
    ingest(st, tmp_path, ashby_capture(tmp_path, "a", list("abcdefghij"), T1))
    ev = ingest(st, tmp_path, ashby_capture(tmp_path, "b", list("ab"), T2), prev_ashby=10)  # 2 < 80 % of 10
    assert "not_observed_in_response" not in names(ev)


def test_endpoint_404_is_an_observation_of_that_endpoint_and_not_terminal(tmp_path):
    st = memory.empty_state()
    ingest(st, tmp_path, gh_capture(tmp_path, "a", [1], T1))
    k = "greenhouse:testboard:1"
    ev = memory.ingest_endpoint(st, k, {"url": "https://boards-api.greenhouse.io/v1/boards/testboard/jobs/1",
                                         "status": 404, "observed_utc": T2, "body_sha256": "ab" * 32,
                                         "file": "raw/live/per_job/x.json.gz"})
    assert names(ev) == ["endpoint_status"] and ev[0]["status"] == 404
    ev3 = ingest(st, tmp_path, gh_capture(tmp_path, "c", [1], T3))
    assert names(ev3, k) == []  # present again: not "relisted" (no verified board absence), not "reopened"
    assert memory.latest_board_observation(st, k)["kind"] == "present"
    assert [e["e"] for e in st["postings"][k]["events"]] == ["first_observed_by_watch", "endpoint_status"]


def test_endpoint_observation_requires_saved_body_hash(tmp_path):
    st = memory.empty_state()
    ingest(st, tmp_path, gh_capture(tmp_path, "a", [1], T1))
    with pytest.raises(memory.FactWithoutSource):
        memory.ingest_endpoint(st, "greenhouse:testboard:1", {"url": "u", "status": 404, "observed_utc": T2,
                                                               "body_sha256": None, "file": None})


def test_older_or_duplicate_capture_is_refused(tmp_path):
    st = memory.empty_state()
    a = gh_capture(tmp_path, "a", [1], T2)
    ingest(st, tmp_path, a)
    with pytest.raises(memory.IngestRefused):
        ingest(st, tmp_path, a)
    with pytest.raises(memory.IngestRefused):
        ingest(st, tmp_path, gh_capture(tmp_path, "older", [1], T1))


def test_capture_table_keeps_original_and_ingest_times(tmp_path):
    st = memory.empty_state()
    rel = gh_capture(tmp_path, "a", [1], T1)
    ingest(st, tmp_path, rel)
    loaded = captures.load_file(tmp_path, rel)
    c = st["captures"][loaded["capture_id"]]
    assert c["body_sha256"] == loaded["sha256"]
    assert c["observed_utc"] == T1 and c["ingested_utc"] == "2026-12-06T00:00:00Z" and c["ingest_mode"] == "replay"
    assert c["completeness"] == "verified" and "meta.total" in c["completeness_basis"]


def test_capture_hash_mismatch_is_refused(tmp_path):
    rel = gh_capture(tmp_path, "a", [1], T1)
    meta = tmp_path / (rel + ".meta.json")
    m = json.loads(meta.read_text())
    m["body_sha256"] = "0" * 64
    meta.write_text(json.dumps(m))
    with pytest.raises(captures.CaptureError):
        captures.load_file(tmp_path, rel)


# ---------------------------------------------------------------- the real two-date replay

def test_real_oct30_to_nov10_databricks_events():
    st = memory.empty_state()
    ingest(st, ROOT, REAL["oct30_dbx"])
    ev = ingest(st, ROOT, REAL["nov10_dbx"])
    assert names(ev).count("first_observed_by_watch") == 93
    assert names(ev).count("absent_from_verified_complete_board") == 75
    assert "relisted_on_board" not in names(ev)
    for i in ("6866549002", "6886281002", "8133691002"):  # the three ids Aditya checked
        e = [x for x in ev if x["posting"] == f"greenhouse:databricks:{i}"]
        assert [x["e"] for x in e] == ["first_observed_by_watch"]
        assert e[0]["at"] == "2026-11-10T23:21:15Z" and e[0]["board_first_capture"] is False


def test_identical_bodies_at_different_times_are_two_observations(tmp_path):
    """Found while implementing: an unchanged board gives byte-identical bodies on two days."""
    st = memory.empty_state()
    ingest(st, tmp_path, gh_capture(tmp_path, "a", [1], T1))
    ingest(st, tmp_path, gh_capture(tmp_path, "b", [1], T2))
    assert len(st["captures"]) == 2 and len({c["body_sha256"] for c in st["captures"].values()}) == 1
