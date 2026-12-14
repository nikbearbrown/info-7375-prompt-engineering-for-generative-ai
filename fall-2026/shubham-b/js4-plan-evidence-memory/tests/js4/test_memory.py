"""PLAN.md §1 revision rule: M1 atomic versioned write, M2 rebase, M3 ownership."""

from __future__ import annotations

import json
import multiprocessing as mp
from pathlib import Path

import pytest

from job_search_agent.js4 import memory as m

GH, AB = ("greenhouse/",), ("ashby/",)
SRC = {"s1": {"kind": "live_fetch"}}


def rec(board: str, status: str = "listed") -> dict:
    return {"board": board, "status": m.fact(status, "s1", "2026-11-29T00:00:00+00:00")}


def seed(folder: Path) -> m.Snapshot:
    base = m.read_newest(folder)
    doc = m.apply(
        base.doc,
        {
            "greenhouse/stripe/1": rec("greenhouse/stripe"),
            "ashby/ramp/a": rec("ashby/ramp"),
        },
        SRC,
    )
    return m.write(
        folder, base, doc, writer="seed", owned_prefixes=GH + AB, run_id="r0"
    )


def log(folder: Path) -> list[dict]:
    return [json.loads(x) for x in (folder / "writes.jsonl").read_text().splitlines()]


def test_versions_count_up_and_validate(tmp_path: Path) -> None:
    assert m.read_newest(tmp_path).version == 0
    v1 = seed(tmp_path)
    assert v1.version == 1 and m.read_newest(tmp_path).doc == v1.doc


def test_stale_write_is_rejected_and_kept(tmp_path: Path) -> None:
    v1 = seed(tmp_path)
    m.write(
        tmp_path,
        v1,
        m.apply(v1.doc, {"ashby/ramp/a": rec("ashby/ramp", "gone")}, SRC),
        writer="ashby",
        owned_prefixes=AB,
        run_id="r1",
    )
    with pytest.raises(m.StaleWrite):
        m.write(
            tmp_path,
            v1,
            m.apply(v1.doc, {}, SRC),
            writer="gh",
            owned_prefixes=GH,
            run_id="r1",
        )
    assert [e["result"] for e in log(tmp_path)][-1] == "stale_write_rejected"
    assert len(list((tmp_path / "rejected").iterdir())) == 1
    assert (
        m.read_newest(tmp_path).doc["postings"]["ashby/ramp/a"]["status"]["value"]
        == "gone"
    )


def test_rebase_keeps_both_writers(tmp_path: Path) -> None:
    v1 = seed(tmp_path)
    m.write(
        tmp_path,
        v1,
        m.apply(v1.doc, {"ashby/ramp/a": rec("ashby/ramp", "gone")}, SRC),
        writer="ashby",
        owned_prefixes=AB,
        run_id="r1",
    )
    snap, rejected = m.write_with_rebase(
        tmp_path,
        v1,
        {"greenhouse/stripe/2": rec("greenhouse/stripe")},
        SRC,
        writer="gh",
        owned_prefixes=GH,
        run_id="r1",
        max_attempts=3,
    )
    assert (snap.version, rejected) == (3, 1)
    p = snap.doc["postings"]
    assert p["ashby/ramp/a"]["status"]["value"] == "gone" and "greenhouse/stripe/2" in p


def test_rebase_stops_when_newer_version_changed_own_keys(tmp_path: Path) -> None:
    v1 = seed(tmp_path)
    m.write(
        tmp_path,
        v1,
        m.apply(v1.doc, {"greenhouse/stripe/1": rec("greenhouse/stripe", "gone")}, SRC),
        writer="gh-other",
        owned_prefixes=GH,
        run_id="r1",
    )
    with pytest.raises(m.StaleWrite, match="memory_conflict"):
        m.write_with_rebase(
            tmp_path,
            v1,
            {"greenhouse/stripe/1": rec("greenhouse/stripe")},
            SRC,
            writer="gh",
            owned_prefixes=GH,
            run_id="r1",
            max_attempts=3,
        )


def test_scope_violation(tmp_path: Path) -> None:
    v1 = seed(tmp_path)
    with pytest.raises(m.ScopeViolation):
        m.write(
            tmp_path,
            v1,
            m.apply(v1.doc, {"ashby/ramp/a": rec("ashby/ramp", "gone")}, SRC),
            writer="gh",
            owned_prefixes=GH,
            run_id="r1",
        )
    assert m.read_newest(tmp_path).version == 1


@pytest.mark.parametrize(
    "bad",
    [
        {"schema": "x"},
        {"schema": m.SCHEMA, "version": 2, "postings": {}, "sources": {}},
        {
            "schema": m.SCHEMA,
            "version": 1,
            "postings": {
                "ashby/ramp/a": {
                    "board": "ashby/ramp",
                    "status": m.fact("listed", "nope", "t"),
                }
            },
            "sources": {},
        },
    ],
)
def test_corrupt_memory_refuses(tmp_path: Path, bad: dict) -> None:
    (tmp_path / "v0001.json").write_text(json.dumps(bad))
    with pytest.raises(m.MemoryCorrupt):
        m.read_newest(tmp_path)


def test_version_gap_refuses(tmp_path: Path) -> None:
    seed(tmp_path)
    (tmp_path / "v0001.json").rename(tmp_path / "v0002.json")
    with pytest.raises(m.MemoryCorrupt, match="gap"):
        m.read_newest(tmp_path)


def _race(folder: str, writer: str, prefix: str, barrier, out) -> None:  # noqa: ANN001
    base = m.read_newest(Path(folder))
    barrier.wait()  # both processes hold the same base before either writes
    try:
        m.write(
            Path(folder),
            base,
            m.apply(base.doc, {f"{prefix}x/{writer}": rec(f"{prefix}x")}, SRC),
            writer=writer,
            owned_prefixes=(prefix,),
            run_id="race",
        )
        out.put("accepted")
    except m.StaleWrite:
        out.put("stale")


def test_two_processes_interleaved_exactly_one_wins(tmp_path: Path) -> None:
    """Chapter 12 case: the race is exercised with real interleaving, not in turn."""
    seed(tmp_path)
    for _ in range(10):
        barrier, out = mp.Barrier(2), mp.Queue()
        procs = [
            mp.Process(target=_race, args=(str(tmp_path), w, p, barrier, out))
            for w, p in (("gh", "greenhouse/"), ("ashby", "ashby/"))
        ]
        for p in procs:
            p.start()
        for p in procs:
            p.join(10)
        assert sorted(out.get() for _ in procs) == ["accepted", "stale"]
    assert m.read_newest(tmp_path).version == 11


def test_sources_are_add_only(tmp_path: Path) -> None:
    v1 = seed(tmp_path)
    doc = m.apply(v1.doc, {}, {})
    doc["sources"]["s1"] = {"kind": "rewritten"}
    with pytest.raises(m.ScopeViolation, match="sources/s1"):
        m.write(tmp_path, v1, doc, writer="gh", owned_prefixes=GH, run_id="r1")
    assert m.apply(v1.doc, {}, {"s1": {"kind": "x"}})["sources"]["s1"] == SRC["s1"]
    sid = m.source_id("gh", {"a": 1})
    assert sid == m.source_id("gh", {"a": 1}) != m.source_id("gh", {"a": 2})
    assert sid.startswith("gh:") and len(sid) == 19
