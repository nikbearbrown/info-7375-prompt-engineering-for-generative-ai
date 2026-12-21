"""(Claude) scripts/claim_graph.py: each check must catch a record that disagrees."""

from __future__ import annotations

import hashlib
import importlib.util
import json
from pathlib import Path
from typing import Any

REPO = Path(__file__).resolve().parents[2]
_spec = importlib.util.spec_from_file_location(
    "claim_graph", REPO / "scripts/claim_graph.py"
)
assert _spec and _spec.loader
cg = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(cg)


def write(root: Path, rel: str, obj: Any) -> str:
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(obj if isinstance(obj, str) else json.dumps(obj))
    return rel


def chain(root: Path, recs: list[dict[str, Any]]) -> None:
    prev, lines = hashlib.sha256(b"").hexdigest(), []
    for r in recs:
        line = json.dumps({**r, "prev_record_sha256": prev}).encode()
        lines.append(line)
        prev = hashlib.sha256(line).hexdigest()
    (root / "data/js5").mkdir(parents=True, exist_ok=True)
    (root / "data/js5/decisions.jsonl").write_bytes(b"\n".join(lines) + b"\n")


def fake_git(tracked: list[str], log: dict[str, str] | None = None) -> Any:
    def git(*args: str) -> str:
        if args[0] == "ls-files":
            return "\n".join(tracked)
        if args[0] == "rev-parse":
            return "abc1234\n"
        if args[0] == "log":
            return (log or {}).get("added" if "--diff-filter=A" in args else "last", "")
        if args[0] == "show":
            return (log or {})["show"]
        raise AssertionError(args)

    return git


def claim(
    cid: str,
    check: str | None,
    text: str,
    expect: dict[str, str],
    records: list[str],
    **args: str,
) -> dict[str, Any]:
    return {
        "id": cid,
        "text": text,
        "check": check,
        "args": args,
        "expect": expect,
        "records": records,
    }


def graph(
    root: Path, claims: list[dict[str, Any]], tracked: list[str], **log: str
) -> dict[str, Any]:
    write(root, "packet/claims.json", {"claims": claims})
    g: dict[str, Any] = cg.build(root, fake_git(tracked, log or None))
    return g


def status(g: dict[str, Any], cid: str) -> str:
    return str(next(n["status"] for n in g["claims"] if n["id"] == cid))


def test_hash_chain_supported_then_tampered_is_contradicted(tmp_path: Path) -> None:
    chain(tmp_path, [{"actor": "human"}, {"actor": "human"}])
    c = claim(
        "C-1",
        "hash_chain",
        "2 records, intact",
        {"records": "2", "intact": "True"},
        ["data/js5/decisions.jsonl"],
    )
    assert (
        status(graph(tmp_path, [c], ["data/js5/decisions.jsonl"]), "C-1") == "supported"
    )
    log = tmp_path / "data/js5/decisions.jsonl"
    log.write_text(log.read_text().replace('"human"', '"agent"', 1))
    assert (
        status(graph(tmp_path, [c], ["data/js5/decisions.jsonl"]), "C-1")
        == "contradicted"
    )


def test_text_that_does_not_state_the_value_is_contradicted(tmp_path: Path) -> None:
    chain(tmp_path, [{"actor": "human"}])
    c = claim(
        "C-1",
        "hash_chain",
        "the log is intact",
        {"records": "1"},
        ["data/js5/decisions.jsonl"],
    )
    g = graph(tmp_path, [c], ["data/js5/decisions.jsonl"])
    assert (
        status(g, "C-1") == "contradicted" and "does not state" in g["claims"][0]["why"]
    )


def test_uncommitted_record_no_check_and_removed(tmp_path: Path) -> None:
    chain(tmp_path, [{"actor": "human"}])
    ok = claim(
        "C-1", "hash_chain", "1 record", {"records": "1"}, ["data/js5/decisions.jsonl"]
    )
    orphan = claim("C-2", None, "every job is live", {}, [])
    gone = {
        **claim("C-3", None, "x", {}, []),
        "removed": {"by": "owner", "why": "no record"},
    }
    g = graph(tmp_path, [ok, orphan, gone], tracked=[])  # nothing committed
    assert [status(g, c) for c in ("C-1", "C-2", "C-3")] == [
        "unsupported",
        "unsupported",
        "removed",
    ]


def test_eval_is_recounted_from_rows_not_its_summary(tmp_path: Path) -> None:
    rows = [
        {
            "agent": "INCLUDE",
            "predicted_agent": "INCLUDE",
            "final": "INCLUDE",
            "expected": "SKIP",
        },
        {
            "agent": "SKIP",
            "predicted_agent": "INCLUDE",
            "final": "SKIP",
            "expected": "SKIP",
        },
    ]
    rel = write(tmp_path, "r.json", {"summary": {"final_skip_rate": 1.0}, "rows": rows})
    got = cg.eval_summary(tmp_path, {"result": rel}, fake_git([]))
    assert got == {
        "evaluated": "2",
        "agent_skipped": "1/2",
        "final_skip_rate": "50%",
        "predictions_held": "1/2",
        "false_positives": "1",
    }


def test_run_counts_count_raw_files_and_catch_lying_stats(tmp_path: Path) -> None:
    raw = write(tmp_path, "raw/b.json", {"jobs": [{}, {}, {}, {}]})
    fetch = write(tmp_path, "fetch.json", {"b": {"raw": raw}})
    prop = {
        "content": {"postings": [{}]},
        "queue_not_reviewed": [],
        "gated": [],
        "stats": {"fetched": 9, "filter_skipped": 8},
    }
    got = cg.run_counts(
        tmp_path,
        {"proposal": write(tmp_path, "p.json", prop), "fetch": fetch},
        fake_git([]),
    )
    assert (got["fetched"], got["skipped"], got["skip_rate"], got["stats_agree"]) == (
        "4",
        "3",
        "75.0%",
        "False",
    )


def test_file_committed_after_the_trigger_is_not_preregistered(tmp_path: Path) -> None:
    write(tmp_path, "NOTE.md", "note")
    rec = write(tmp_path, "rec.json", {"triggered_at_utc": "2026-12-13T21:00:00Z"})
    log = {
        "added": "aaaaaaa 2026-12-13T16:30:00-05:00",
        "last": "aaaaaaa 2026-12-13T16:30:00-05:00",
        "show": "note",
    }
    got = cg.committed_before(
        tmp_path, {"file": "NOTE.md", "record": rec}, fake_git([], log)
    )
    assert (
        got["before_trigger"] == "False" and got["unchanged_since"] == "True"
    )  # 21:30Z > 21:00Z


def test_committed_file_is_read_relative_to_the_root(tmp_path: Path) -> None:
    """(Claude, after review F1) ``rev:./path`` so the check works in the course repo,
    where the folder is not the repository's top level."""
    write(tmp_path, "NOTE.md", "note")
    rec = write(tmp_path, "rec.json", {"triggered_at_utc": "2026-12-13T21:00:00Z"})
    log = {"added": "aaaaaaa 2026-12-13T15:00:00-05:00", "last": "aaaaaaa x"}
    seen: list[tuple[str, ...]] = []
    inner = fake_git([], {**log, "show": "note"})

    def git(*args: str) -> str:
        seen.append(args)
        return str(inner(*args))

    cg.committed_before(tmp_path, {"file": "NOTE.md", "record": rec}, git)
    assert ("show", "aaaaaaa:./NOTE.md") in seen


def test_tag_citing_an_unsupported_claim_is_reported(tmp_path: Path) -> None:
    write(tmp_path, "packet/evidence.md", "We skip a lot [claim C-2] and [claim C-9].")
    g = graph(tmp_path, [claim("C-2", None, "every job is live", {}, [])], [])
    assert set(g["citations_not_supported"]) == {"C-2", "C-9"}


def test_claim_graph_imports_only_the_standard_library() -> None:
    src = (REPO / "scripts/claim_graph.py").read_text().splitlines()
    imports = [x for x in src if x.startswith(("import ", "from "))]
    assert not [x for x in imports if "job_search_agent" in x]


def test_junit_record_counts_and_a_failure_is_not_all_passed(tmp_path: Path) -> None:
    xml = (
        '<testsuites><testsuite tests="1223" failures="{f}" errors="0" '
        'time="31.481"/></testsuites>'
    )
    write(tmp_path, "ok.xml", xml.format(f=0))
    write(tmp_path, "bad.xml", xml.format(f=1))
    ok = cg.junit_summary(tmp_path, {"junit": "ok.xml"}, fake_git([]))
    bad = cg.junit_summary(tmp_path, {"junit": "bad.xml"}, fake_git([]))
    assert (ok["tests"], ok["all_passed"], ok["seconds"]) == ("1,223", "True", "31.48")
    assert bad["all_passed"] == "False"
