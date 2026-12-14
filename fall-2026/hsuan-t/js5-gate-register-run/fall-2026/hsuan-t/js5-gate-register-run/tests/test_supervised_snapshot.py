"""F7: the supervised run reads the shortlist once, gates that snapshot, and uses only it."""

import json
import subprocess
from datetime import datetime, timedelta, timezone
from pathlib import Path

import supervised_run
from gate.fingerprint import fingerprint_postings

NOW = datetime(2026, 12, 13, 12, 0, 0, tzinfo=timezone.utc)
JS5_REL = Path(supervised_run.JS5_DIR).relative_to(supervised_run.repo_root(supervised_run.JS5_DIR)).as_posix()


def _posting(pid, board="acme"):
    return {"board": board, "posting_id": pid, "title": "Engineer", "location": "Remote",
            "url": f"https://boards.greenhouse.io/{board}/jobs/{pid}"}


def _repo(tmp_path, postings, cleared="Reviewer", approved=None):
    """A scratch repository with a shortlist and an APPROVAL.md cleared in a commit."""
    (tmp_path / ".git").mkdir()
    shortlist = tmp_path / "shortlist" / "shortlist.json"
    shortlist.parent.mkdir()
    shortlist.write_text(json.dumps({"postings": postings}), encoding="utf-8")
    fp = approved or fingerprint_postings(postings)
    approval = tmp_path / JS5_REL / "APPROVAL.md"
    approval.parent.mkdir(parents=True)
    approval.write_text(f"# A\n\n## Cleared by\n\n{cleared}\n\n## Approved fingerprint\n\n{fp}\n", encoding="utf-8")
    return shortlist


def _run(monkeypatch, tmp_path, fetch=None, after_gate=None):
    monkeypatch.setattr(supervised_run, "JS5_DIR", tmp_path / JS5_REL)
    monkeypatch.setattr(supervised_run, "clearance_time", lambda root, rel: NOW - timedelta(hours=1))
    return supervised_run.run(tmp_path, tmp_path / "runs", NOW, fetch, "test", after_gate=after_gate)


def test_run_uses_gated_snapshot(monkeypatch, tmp_path):
    shortlist = _repo(tmp_path, [_posting("101"), _posting("102")])
    original = shortlist.read_bytes()

    def tamper():
        shortlist.write_text(json.dumps({"postings": [_posting("999")]}), encoding="utf-8")

    fetched = []

    def fetch(url):
        fetched.append(url)
        return 200, b"{}"

    decision, done, out = _run(monkeypatch, tmp_path, fetch=fetch, after_gate=tamper)
    assert decision.outcome == "approve"
    assert done == ["101", "102"]
    assert (out / "snapshot.json").read_bytes() == original
    assert not any("999" in url for url in fetched)
    log = (out / "run.log").read_text(encoding="utf-8")
    assert log.startswith("LIVE") and "999" not in log


def test_edited_shortlist_is_refused_and_nothing_processed(monkeypatch, tmp_path):
    _repo(tmp_path, [_posting("101")], approved="0" * 64)
    decision, done, out = _run(monkeypatch, tmp_path)
    assert decision.outcome == "refuse" and done == []
    assert "decision: refuse" in (out / "gate-decision.txt").read_text(encoding="utf-8")


def test_seeded_run_says_why_and_lists_every_id(monkeypatch, tmp_path):
    _repo(tmp_path, [_posting("101"), _posting("102")])
    decision, done, out = _run(monkeypatch, tmp_path)
    lines = (out / "run.log").read_text(encoding="utf-8").splitlines()
    assert lines[0].startswith("SEEDED") and lines[1].startswith("reason: ")
    assert all(any(pid in line for line in lines) for pid in ("101", "102"))
    text = (out / "gate-decision.txt").read_text(encoding="utf-8")
    assert text.count(fingerprint_postings([_posting("101"), _posting("102")])) == 2


def test_closed_posting_and_off_list_host():
    assert supervised_run.posting_state(_posting("1"), "https://boards-api.greenhouse.io/x", 404, b"") == "closed"
    try:
        supervised_run.http_get("https://example.com/jobs")
    except ValueError as err:
        assert "allow-list" in str(err)
    else:
        raise AssertionError("a host off the allow-list was requested")


def test_clearance_time_reads_git(tmp_path):
    def git(*args):
        subprocess.run(["git", "-c", "commit.gpgsign=false", *args], cwd=tmp_path, check=True, capture_output=True,
                       env={"GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@example.invalid", "GIT_CONFIG_GLOBAL": "/dev/null",
                            "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@example.invalid",
                            "GIT_COMMITTER_DATE": "2026-12-12T10:00:00+0000", "GIT_AUTHOR_DATE": "2026-12-12T10:00:00+0000"})
    git("init", "-q")
    (tmp_path / "A.md").write_text("## Cleared by\n\nReviewer\n", encoding="utf-8")
    git("add", "-A")
    git("commit", "-q", "-m", "clear")
    assert supervised_run.clearance_time(tmp_path, "A.md") == datetime(2026, 12, 12, 10, tzinfo=timezone.utc)
