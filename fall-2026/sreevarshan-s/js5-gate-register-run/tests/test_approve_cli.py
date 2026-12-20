"""Approval CLI (APPROVAL.md 10). Written alongside js5/approve.py (not strictly first; see FRICTIONAL.md).

Scripted input and a fake TTY are possible only through run(test_mode=True), which always writes
TEST records into a temporary folder. No test writes into approvals/.
"""
import io
import json
import subprocess
import sys

import pytest

from js5 import approval as a
from js5 import approve
from js5 import supervised_run as sr
from tests.conftest import REPO, SEEDED_APPROVE, SEEDED_RUN, seeded_proposal, seeded_root


@pytest.fixture
def env(tmp_path):
    root = seeded_root(tmp_path)
    p = seeded_proposal(root)
    prop = tmp_path / "proposal.json"
    prop.write_text(json.dumps(p, indent=2), encoding="utf-8")
    return root, p, prop, tmp_path / "approvals"


def answers(p, decision="approve", name=a.TEST_APPROVER, prefix=None, flags=True, question=None):
    out = [name, prefix or p["fingerprint"][:12], decision]
    if flags:
        for q in p["postings"]:
            out += list(q["flags"])
    if question:
        out.append(question)
    return out


def call(env, script, *, tty=True, clock=SEEDED_APPROVE, test_mode=True):
    root, p, prop, appr = env
    it = iter(script)
    buf = io.StringIO()
    path = approve.run(prop, approvals_dir=appr, read=lambda: next(it, None), write=buf.write,
                       isatty=lambda: tty, clock=lambda: clock, test_mode=test_mode,
                       spec_path=root / "APPROVAL.md")
    return path, buf.getvalue()


def test_test_mode_record_is_a_labelled_fixture_and_validates(env):
    root, p, prop, appr = env
    path, shown = call(env, answers(p))
    rec = json.loads(path.read_text(encoding="utf-8"))
    assert path.name == f"{p['fingerprint']}.json"
    assert rec["fixture"] is True and rec["reviewer"] == a.TEST_APPROVER and rec["recorded_by"] == a.TEST_RECORDER
    assert rec["approved_at"] == SEEDED_APPROVE and "TEST MODE" in shown
    v = a.validate(p, rec, now=SEEDED_RUN, root=root, spec_path=root / "APPROVAL.md", test_mode=True)
    assert v["effective"] == "approve", v["failed"]
    # the same record is refused in production (rules 4, 5, 6)
    v = a.validate(p, rec, now=SEEDED_RUN, root=root, spec_path=root / "APPROVAL.md", test_mode=False)
    assert v["effective"] == "refused_by_gate" and {4, 5, 6} <= set(v["failed"])


def test_shows_every_posting_flag_fingerprint_and_hash(env):
    _, p, _, _ = env
    _, shown = call(env, answers(p))
    assert p["fingerprint"] in shown and p["expires_at"] in shown
    for q in p["postings"]:
        assert f"{q['board']}:{q['id']}" in shown and q["title"] in shown
        assert all(f in shown for f in q["flags"])
    assert all(sha in shown for sha in p["source_snapshot"]["files"].values())
    assert "not a claim of eligibility" in shown


def test_refuses_without_a_tty(env):
    _, p, _, appr = env
    with pytest.raises(approve.Abort, match="interactive terminal"):
        call(env, answers(p), tty=False)
    assert not appr.exists()


@pytest.mark.parametrize("cut", [0, 1, 2, 3, 5])
def test_silence_records_nothing(env, cut):
    _, p, _, appr = env
    with pytest.raises(approve.Abort):
        call(env, answers(p)[:cut])
    assert not appr.exists() or not list(appr.iterdir())


def test_wrong_prefix_or_name_or_flag_records_nothing(env):
    _, p, _, appr = env
    with pytest.raises(approve.Abort, match="prefix"):
        call(env, answers(p, prefix="0" * 12))
    with pytest.raises(approve.Abort, match="name"):
        call(env, answers(p, name="Claude"))
    bad = answers(p)
    bad[3] = "gone_twin_typo"
    with pytest.raises(approve.Abort, match="not acknowledged"):
        call(env, bad)
    assert not appr.exists() or not list(appr.iterdir())


def test_unknown_decision_records_nothing(env):
    _, p, _, _ = env
    with pytest.raises(approve.Abort, match="unknown decision"):
        call(env, answers(p, decision="yes"))


def test_escalate_needs_a_question(env):
    _, p, _, _ = env
    path, _ = call(env, answers(p, decision="escalate", question="Does Stripe sponsor this role?"))
    assert json.loads(path.read_text())["question"] == "Does Stripe sponsor this role?"


def test_refuse_is_recorded_and_never_authorizes(env):
    root, p, _, _ = env
    path, _ = call(env, answers(p, decision="refuse"))
    rec = json.loads(path.read_text())
    v = a.validate(p, rec, now=SEEDED_RUN, root=root, spec_path=root / "APPROVAL.md", test_mode=True)
    assert v["effective"] == "refuse" and v["authorized"] is False


def test_never_overwrites(env):
    _, p, _, _ = env
    call(env, answers(p))
    with pytest.raises(approve.Abort, match="never overwritten"):
        call(env, answers(p, decision="refuse"))


def test_approve_refused_for_expired_proposal(env):
    _, p, _, _ = env
    with pytest.raises(approve.Abort, match="not possible"):
        call(env, answers(p), clock=p["expires_at"])


def test_changed_proposal_refused_before_any_question(env):
    _, p, prop, appr = env
    q = json.loads(prop.read_text())
    q["postings"][0]["id"] = "7983456"
    prop.write_text(json.dumps(q))
    with pytest.raises(approve.Abort, match="was changed"):
        call(env, answers(p))


def test_test_mode_proposal_cannot_be_recorded_as_production(env):
    _, p, _, _ = env
    with pytest.raises(approve.Abort, match="approver"):
        call(env, answers(p, name=a.REAL_APPROVER), test_mode=False)


def test_test_mode_never_writes_into_approvals(env, monkeypatch):
    root, p, prop, _ = env
    it = iter(answers(p))
    with pytest.raises(approve.Abort, match="never writes into approvals"):
        approve.run(prop, approvals_dir=approve.APPROVALS, read=lambda: next(it, None), write=lambda s: None,
                    isatty=lambda: True, clock=lambda: SEEDED_APPROVE, test_mode=True)


def test_cli_refuses_when_not_a_terminal(env):
    """The real entry point, with piped stdin (as in Claude Code's shell): nothing is recorded."""
    _, p, prop, _ = env
    before = sorted(x.name for x in (REPO / "approvals").glob("*")) if (REPO / "approvals").exists() else []
    r = subprocess.run([sys.executable, "-m", "js5.approve", str(prop)], cwd=REPO, input="\n".join(answers(p)),
                       capture_output=True, text=True, env={"PYTHONDONTWRITEBYTECODE": "1", "PATH": "/usr/bin:/bin"})
    assert r.returncode == 1 and "interactive terminal" in r.stderr
    after = sorted(x.name for x in (REPO / "approvals").glob("*")) if (REPO / "approvals").exists() else []
    assert before == after


def test_cli_has_no_clock_or_folder_or_test_options():
    src = (REPO / "js5" / "approve.py").read_text(encoding="utf-8")
    main = src[src.index("def main"):]
    assert "test_mode=False" in main and "argparse" not in main and "--now" not in main
