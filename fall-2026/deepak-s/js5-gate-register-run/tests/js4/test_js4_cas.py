"""Versioned shared files: compare-and-swap, stale-write rejection, the lock (PLAN.md section 0).
SEEDED, offline. Written by Claude Code (claude-opus-5-5), 2026-12-06."""
import hashlib
import json
import threading

import pytest

from jobwatch import js4cas
from jobwatch.policy import Policy
from jobwatch.tools import LockTimeout, Tools

DOC = {"version": 0, "entries": [], "history": []}


@pytest.fixture
def notes_tools(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    tools = Tools(Policy(str(tmp_path), read_dirs=("notes",), write_dirs=("notes",)), allow_rewrite=True)
    js4cas.create(tools, js4cas.NOTES, js4cas.NOTES_LOCK, DOC)
    return tmp_path, tools


def add(entry):
    def build(d):
        d["entries"].append(entry)
        return d
    return build


def test_accepted_write_increments_version_by_one(notes_tools):
    path, tools = notes_tools
    res = js4cas.cas_write(tools, js4cas.NOTES, js4cas.NOTES_LOCK, 0, add({"x": 1}))
    assert (res["version_before"], res["version_after"]) == (0, 1)
    assert json.loads((path / "notes/notes.json").read_text())["version"] == 1


def test_stale_write_is_rejected_and_nothing_is_written_or_merged(notes_tools):
    path, tools = notes_tools
    js4cas.cas_write(tools, js4cas.NOTES, js4cas.NOTES_LOCK, 0, add({"x": 1}))
    before = (path / "notes/notes.json").read_bytes()
    with pytest.raises(js4cas.StaleWrite) as e:
        js4cas.cas_write(tools, js4cas.NOTES, js4cas.NOTES_LOCK, 0, add({"x": 2}))
    assert (e.value.expected, e.value.found) == (0, 1)
    assert e.value.sha_found == hashlib.sha256(before).hexdigest()
    assert (path / "notes/notes.json").read_bytes() == before  # byte-identical: no partial merge


def test_two_writers_on_the_same_version_exactly_one_is_accepted(notes_tools):
    """The premortem's lost update cannot happen: both read v0, both try v1, one is rejected."""
    path, tools = notes_tools
    barrier = threading.Barrier(2)
    results = {}

    def writer(name):
        doc, _ = js4cas.read(tools, js4cas.NOTES)
        barrier.wait()
        try:
            js4cas.cas_write(tools, js4cas.NOTES, js4cas.NOTES_LOCK, doc["version"], add({"by": name}))
            results[name] = "accepted"
        except js4cas.StaleWrite:
            results[name] = "stale"

    ts = [threading.Thread(target=writer, args=(n,)) for n in ("A", "B")]
    [t.start() for t in ts]
    [t.join() for t in ts]
    assert sorted(results.values()) == ["accepted", "stale"]
    final = json.loads((path / "notes/notes.json").read_text())
    assert final["version"] == 1 and len(final["entries"]) == 1


def test_lock_held_by_another_writer_times_out_and_is_never_broken(notes_tools):
    path, tools = notes_tools
    held, release = threading.Event(), threading.Event()

    def holder():
        with tools.locked(js4cas.NOTES_LOCK):
            held.set()
            release.wait(5)

    t = threading.Thread(target=holder)
    t.start()
    held.wait(5)
    other = Tools(Policy(str(path), read_dirs=("notes",), write_dirs=("notes",)), allow_rewrite=True)
    with pytest.raises(LockTimeout):
        with other.locked(js4cas.NOTES_LOCK, timeout=0.2):
            pass
    release.set()
    t.join()
    assert (path / "notes/notes.json.lock").exists()  # the lock file persists; it is never deleted


def test_init_refuses_when_the_file_exists(notes_tools):
    path, tools = notes_tools
    with pytest.raises(FileExistsError):
        js4cas.create(tools, js4cas.NOTES, js4cas.NOTES_LOCK, DOC)


def test_absent_or_versionless_file_is_not_versioned(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    tools = Tools(Policy(str(tmp_path), read_dirs=("notes",), write_dirs=("notes",)))
    with pytest.raises(js4cas.NotVersioned):
        js4cas.read(tools, js4cas.NOTES)
    with pytest.raises(js4cas.NotVersioned):
        js4cas.parse(b'{"entries": []}', "notes.json")


def test_lock_path_outside_the_grants_is_denied(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    from jobwatch.tools import PolicyDenied

    tools = Tools(Policy(str(tmp_path), read_dirs=("notes",)))
    with pytest.raises(PolicyDenied):
        with tools.locked("elsewhere/x.lock"):
            pass
