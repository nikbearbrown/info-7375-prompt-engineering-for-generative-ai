"""F7 tests beyond the contract: the gate command and the run record, on SEEDED data with a fake Claude.

Why: the contract tests call agent.gate and agent.run directly; these check the two promises the
command line adds. A script or piped input can never approve (only a person at a terminal is
asked), and a card changed after an approval loses its yes (deferred) when the approval is checked again. Also
that each run keeps every Claude reply and never writes into an earlier run's folder.
"""

import json
from datetime import datetime, timedelta, timezone

from agent.__main__ import main
from agent.budget import Limits
from agent.claude.reply import Reply
from agent.common.paths import Paths
from agent.gate import card_hash, fingerprint
from agent.run import run_once

NOW = datetime(2026, 12, 20, 13, 0, tzinfo=timezone.utc)
TEXT = "<p>Build payment APIs.</p><ul><li>Experience with Python</li></ul>"


def _board(n):
    jobs = [{"id": 100 + i, "title": "Backend Engineer", "location": {"name": "New York, NY, United States"},
             "content": TEXT, "absolute_url": f"https://stripe.com/jobs/{100 + i}"} for i in range(n)]
    return json.dumps({"jobs": jobs, "meta": {"total": n}}).encode()


def _ask(system, user, timeout_s=None):
    return Reply(json.dumps({
        "role_kind": {"value": "engineering", "quote": "Build payment APIs."},
        "required_skills": [{"skill": "Python", "alternatives": [], "quote": "Experience with Python"}],
        "required_concepts": [], "preferred_skills": [], "years_required": None, "years_cap": None, "no_sponsorship": None, "salary_max": None}), "end_turn",
        {"via": "fake"})


def _run(tmp_path, n=2, now=NOW):
    (tmp_path / "data").mkdir(exist_ok=True)
    (tmp_path / "data" / "boards.json").write_text(json.dumps({"boards": [{"name": "stripe", "ats": "greenhouse", "slug": "stripe"}]}))
    return run_once(Paths(out=tmp_path, repo=tmp_path), fetch=lambda url: _board(n), ask=_ask,
                    limits=Limits(boards=3, claude_calls=10), now=now, label="SEEDED")


def test_each_claude_reply_is_kept_and_each_run_gets_its_own_folder(tmp_path):
    r1 = _run(tmp_path, n=2)
    replies = (r1.run_dir / "claude_replies.jsonl").read_text().splitlines()
    assert len(replies) == 2 and json.loads(replies[0])["meta"] == {"via": "fake"}
    r2 = _run(tmp_path, n=3)                     # same second, one new posting
    assert r2.run_dir != r1.run_dir and r2.counts["claude_calls"] == 1


def test_piped_input_never_approves(tmp_path, monkeypatch, capsys):
    r = _run(tmp_path)
    monkeypatch.setattr("sys.stdin.isatty", lambda: False)
    assert main(["gate", str(r.run_dir)]) == 2            # defer
    saved = json.loads((r.run_dir / "approval.json").read_text())
    assert saved["decision"] == "defer" and saved["cleared_by"] == "nobody"
    assert not (r.run_dir / "approved.md").exists()


def test_a_card_changed_after_the_approval_is_refused_on_check(tmp_path, capsys):
    r = _run(tmp_path)
    cards = json.loads((r.run_dir / "cards.json").read_text())
    # An approval as Isaac's terminal answer would write it (the test stands in for the person).
    approval = {"decision": "approve", "fingerprint": fingerprint(cards), "cleared_by": "Isaac",
                "at": (datetime.now(timezone.utc) - timedelta(minutes=5)).isoformat(),
                "per_card": [{"board": c["board"], "posting_id": c["posting_id"], "card_sha256": card_hash(c),
                              "decision": "approve"} for c in cards]}
    (r.run_dir / "approval.json").write_text(json.dumps(approval))
    assert main(["gate", str(r.run_dir), "--check"]) == 0          # approve
    for c in cards:                                                # every card edited after the yes
        c["reason"] = "edited after the approval"
    (r.run_dir / "cards.json").write_text(json.dumps(cards))
    assert main(["gate", str(r.run_dir), "--check"]) == 2          # no yes holds: all deferred
    out = capsys.readouterr().out
    assert "cards changed" in out and "approved 0" in out
