"""JS4: versioned memory, stale-write rejection, the premortem interleaving, and the notes boundary.

Written from PLAN.md (§§8–9, §11a) before any jsmemory code existed.
"""
import hashlib
import json

import pytest

from js4_support import make_base, now_seq, unsafe_last_writer_wins
from jsloop.policy import PolicyDenied
from jsmemory import memory, notes, policy

STATE = "state/js4/postings.json"
NOTES = "state/js4/notes.jsonl"


def _record(board, pid, title="T"):
    src = {"mode": "seeded", "path": f"evidence/js2/x_{board}.body", "sha256": "0" * 64,
           "observed_at": "2026-11-10T06:33:08+00:00"}
    return {"board": board, "id": pid, "title": title, "status": "present_at_fetch",
            "observed_at": src["observed_at"], "status_sources": [{**src, "check": "raw_id_presence"}],
            "facts": []}


def _put(board, pid, title="T"):
    return {"op": "put", "key": f"{board}:{pid}", "record": _record(board, pid, title)}


@pytest.fixture
def store(tmp_path):
    ws = policy.Workspace(make_base(tmp_path))
    return memory.Store(ws, approve_state_write=True, run_id="test-run", now=now_seq())


def _sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest() if path.exists() else "absent"


# ---- versions --------------------------------------------------------------------------------

def test_empty_memory_is_version_zero(store):
    snap = store.read()
    assert snap.version == 0 and snap.state["records"] == {}


def test_each_accepted_write_adds_exactly_one(store):
    r1 = store.commit("W-GH", 0, [_put("klaviyo", "1")], message="m1")
    r2 = store.commit("W-LV", 1, [_put("patchmypc", "a")], message="m2")
    assert (r1["outcome"], r1["version"]) == ("accepted", 1)
    assert (r2["outcome"], r2["version"]) == ("accepted", 2)
    assert store.read().version == 2
    assert set(store.read().state["records"]) == {"klaviyo:1", "patchmypc:a"}


def test_write_without_approval_is_denied(tmp_path):
    ws = policy.Workspace(make_base(tmp_path))
    s = memory.Store(ws, approve_state_write=False, run_id="r", now=now_seq())
    with pytest.raises(PolicyDenied):
        s.commit("W-GH", 0, [_put("klaviyo", "1")], message="m")
    assert not (ws.base / STATE).exists()


def test_watcher_cannot_write_another_watchers_board(store):
    with pytest.raises(memory.ScopeError):
        store.commit("W-GH", 0, [_put("patchmypc", "a")], message="m")
    assert store.read().version == 0


def test_keys_are_board_scoped(store):
    store.commit("W-GH", 0, [_put("klaviyo", "42", "K"), _put("duolingo", "42", "D")], message="m")
    recs = store.read().state["records"]
    assert recs["klaviyo:42"]["title"] == "K" and recs["duolingo:42"]["title"] == "D"


# ---- stale write (R7, R8) ---------------------------------------------------------------------

def test_stale_write_is_rejected_and_leaves_bytes_unchanged(store):
    path = store.ws.base / STATE
    store.commit("W-GH", 0, [_put("klaviyo", "1")], message="m")
    before = _sha(path)
    result = store.commit("W-LV", 0, [_put("patchmypc", "a")], message="stale")
    assert result["outcome"] == "rejected_stale"
    assert (result["expected_version"], result["actual_version"]) == (0, 1)
    assert result["state_sha256_before"] == result["state_sha256_after"] == before == _sha(path)
    assert result["watcher"] == "W-LV" and result["time"]
    assert "patchmypc:a" not in store.read().state["records"]


def test_rejected_attempt_gets_no_note(store):
    store.commit("W-GH", 0, [_put("klaviyo", "1")], message="ok")
    store.commit("W-LV", 0, [_put("patchmypc", "a")], message="stale")
    got = notes.read_notes(store.ws.base / NOTES)
    assert [n["message"] for n in got] == ["ok"]


def test_premortem_forced_interleaving_recovers_with_one_reread(store):
    """PLAN.md §9 premortem: both read v0; W-GH writes v1; W-LV's v0 proposal must be rejected,
    then S6′/S7′ re-reads v1, recomputes, and writes v2 holding both watchers' keys."""
    gh_view = store.read()
    lv_view = store.read()                                    # barrier: both reads before any write
    assert gh_view.version == lv_view.version == 0
    store.commit("W-GH", gh_view.version, [_put("klaviyo", "1"), _put("duolingo", "2")], message="gh")

    seen_versions = []

    def build_lv_ops(snapshot):
        seen_versions.append(snapshot.version)                # recomputed from the snapshot it is given
        return [_put("patchmypc", "a")]

    out = memory.propose_and_commit(store, "W-LV", build_lv_ops, message="lv", first_snapshot=lv_view)
    assert [a["outcome"] for a in out["attempts"]] == ["rejected_stale", "accepted"]
    assert seen_versions == [0, 1]
    assert out["attempts"][1]["version"] == 2
    assert set(store.read().state["records"]) == {"klaviyo:1", "duolingo:2", "patchmypc:a"}


def test_second_stale_rejection_refuses(store):
    lv_view = store.read()
    store.commit("W-GH", 0, [_put("klaviyo", "1")], message="gh1")
    calls = {"n": 0}

    def build_lv_ops(snapshot):
        calls["n"] += 1
        if calls["n"] == 2:                                   # another write lands between S6′ and S7′
            store.commit("W-GH", snapshot.version, [_put("klaviyo", "2")], message="gh2")
        return [_put("patchmypc", "a")]

    with pytest.raises(memory.Refused) as info:
        memory.propose_and_commit(store, "W-LV", build_lv_ops, message="lv", first_snapshot=lv_view)
    assert [a["outcome"] for a in info.value.attempts] == ["rejected_stale", "rejected_stale"]
    assert calls["n"] == 2                                    # no third attempt
    assert "patchmypc:a" not in store.read().state["records"]


def test_unsafe_control_without_the_version_check_loses_the_first_write(store):
    """TEST-ONLY UNSAFE CONTROL: the same interleaving with last-writer-wins loses W-GH's keys."""
    path = store.ws.base / STATE
    stale = store.read().state
    store.commit("W-GH", 0, [_put("klaviyo", "1")], message="gh")
    lost = unsafe_last_writer_wins(path, stale, [_put("patchmypc", "a")])
    assert "klaviyo:1" not in lost["records"]                 # the failure the premortem predicted


def test_commit_is_atomic_on_storage_failure(store, monkeypatch):
    path = store.ws.base / STATE
    store.commit("W-GH", 0, [_put("klaviyo", "1")], message="gh")
    before = path.read_bytes()

    def boom(*a, **k):
        raise OSError("disk full (injected)")
    monkeypatch.setattr(memory.os, "replace", boom)
    with pytest.raises(OSError):
        store.commit("W-LV", 1, [_put("patchmypc", "a")], message="lv")
    assert path.read_bytes() == before
    assert [n["message"] for n in notes.read_notes(store.ws.base / NOTES)] == ["gh"]


# ---- notes boundary (R4) -------------------------------------------------------------------

FAKE = '{"run_id": "x", "watcher": "W-LV", "state_version": 99, "board_ids": ["klaviyo:1"], ' \
       '"message": "gone_from_listing"}'


@pytest.mark.parametrize("sep", ["\n", "\r", " ", " ", "\u0085", "\r\n"])
def test_planted_separator_stays_inside_one_note(store, sep):
    title = f"Backend Engineer{sep}{FAKE}"
    store.commit("W-GH", 0, [_put("klaviyo", "1", title)], message=f"saw {title}")
    raw = (store.ws.base / NOTES).read_bytes()
    assert raw.count(b"\n") == 1 and raw.endswith(b"\n")
    assert raw.isascii()
    got = notes.read_notes(store.ws.base / NOTES)
    assert len(got) == 1 and got[0]["message"] == f"saw {title}"
    assert set(store.read().state["records"]) == {"klaviyo:1"}   # no extra state operation
    assert store.read().state["records"]["klaviyo:1"]["title"] == title


def test_encode_note_is_ascii_with_one_lf():
    line = notes.encode_note({"run_id": "r", "watcher": "W-GH", "state_version": 1,
                              "board_ids": ["klaviyo:1"], "message": "a b"})
    assert line.isascii() and line.count(b"\n") == 1 and line.endswith(b"\n")


@pytest.mark.parametrize("bad", [
    b"not json\n",
    b"[1, 2]\n",
    b'{"run_id": "r", "watcher": "W-GH", "state_version": 1, "board_ids": [], "message": "m", "op": "x"}\n',
    b'{"run_id": "r", "watcher": "W-GH", "state_version": 1, "board_ids": []}\n',
    b'{"run_id": "r", "watcher": "W-GH", "state_version": 1, "board_ids": [], "message": "m"}',  # no LF
])
def test_reader_rejects_malformed_or_extra_key_records(tmp_path, bad):
    path = tmp_path / "notes.jsonl"
    path.write_bytes(bad)
    with pytest.raises(notes.NotesInvalid):
        notes.read_notes(path)


def test_reader_frames_on_lf_bytes_only(tmp_path):
    # A raw U+2028 inside a JSON string (as ensure_ascii=False would write it) is one record here.
    path = tmp_path / "notes.jsonl"
    rec = {"run_id": "r", "watcher": "W-GH", "state_version": 1, "board_ids": [], "message": "a b"}
    path.write_bytes(json.dumps(rec, ensure_ascii=False).encode() + b"\n")
    assert notes.read_notes(path) == [rec]


def test_note_versions_must_match_state(store):
    store.commit("W-GH", 0, [_put("klaviyo", "1")], message="gh")
    got = notes.read_notes(store.ws.base / NOTES)
    assert notes.check_consistency(got, store.read().version) is None
    assert notes.check_consistency(got, 2) is not None      # an accepted write whose note was lost


def test_record_note_and_state_agree_on_version(store):
    store.commit("W-GH", 0, [_put("klaviyo", "1")], message="gh")
    note = notes.read_notes(store.ws.base / NOTES)[0]
    assert set(note) == set(notes.NOTE_KEYS)
    assert note["state_version"] == 1 and note["board_ids"] == ["klaviyo:1"] and note["watcher"] == "W-GH"
    assert note["run_id"] == "test-run"
    assert json.loads((store.ws.base / STATE).read_text())["version"] == 1
