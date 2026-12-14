"""check_order.py's approval-before-supervised-run line, judged on scratch git histories."""

import os
import shutil
import subprocess
import sys
from pathlib import Path

JS5 = "fall-2026/hsuan-t/js5-gate-register-run"
CHECK_ORDER = Path(__file__).resolve().parents[1] / "check_order.py"
WHEN = ("2026-01-01T10:00:00 +0000", "2026-01-02T10:00:00 +0000",
        "2026-01-03T10:00:00 +0000", "2026-01-04T10:00:00 +0000")


def git(repo: Path, *args: str, when: str | None = None) -> None:
    env = {**os.environ, "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1",
           "GIT_AUTHOR_NAME": "test", "GIT_AUTHOR_EMAIL": "test@example.invalid",
           "GIT_COMMITTER_NAME": "test", "GIT_COMMITTER_EMAIL": "test@example.invalid"}
    if when:
        env["GIT_AUTHOR_DATE"] = env["GIT_COMMITTER_DATE"] = when
    subprocess.run(["git", "-c", "commit.gpgsign=false", "-c", "core.hooksPath=" + os.devnull, *args],
                   cwd=repo, env=env, check=True, capture_output=True, text=True)


def write_commit(repo: Path, rel: str, text: str, when: str) -> None:
    path = repo / JS5 / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", rel, when=when)


def approval(cleared: str) -> str:
    return f"# Approval\n\n## Cleared by\n\n{cleared}\n\n## Approved fingerprint\n\n{'a' * 64}\n"


def history(tmp_path: Path, run_first: bool | None) -> Path:
    repo = tmp_path / "repo"
    (repo / JS5).mkdir(parents=True)
    git(repo, "init", "-q")
    shutil.copy2(CHECK_ORDER, repo / JS5 / "check_order.py")
    (repo / JS5 / "REGISTER.md").write_text(
        "# R\n\n" + "".join(f"## {s}\n\nx\n\n" for s in ("Data", "Owners", "Never", "People", "Deferral")))
    write_commit(repo, "APPROVAL.md", approval("PENDING"), WHEN[0])
    write_commit(repo, "gate/__init__.py", '"""Gate."""\n', WHEN[1])
    steps = [("APPROVAL.md", approval("Reviewer")), ("runs/supervised-2026-01-03T100000Z/run.log", "SEEDED\n")]
    if run_first is None:
        steps = steps[:1]
    elif run_first:
        steps.reverse()
    for (rel, text), when in zip(steps, WHEN[2:]):
        write_commit(repo, rel, text, when)
    return repo


def supervised_line(repo: Path) -> tuple[str, int]:
    result = subprocess.run([sys.executable, str(repo / JS5 / "check_order.py")],
                            cwd=repo, capture_output=True, text=True, timeout=60)
    lines = [ln for ln in result.stdout.splitlines() if ln.startswith("approval-before-supervised-run: ")]
    assert lines, result.stdout + result.stderr
    return lines[0], result.returncode


def test_run_after_clearance_is_pass(tmp_path):
    line, code = supervised_line(history(tmp_path, run_first=False))
    assert line.startswith("approval-before-supervised-run: PASS"), line
    assert code == 0


def test_run_before_clearance_is_fail_and_exit_1(tmp_path):
    line, code = supervised_line(history(tmp_path, run_first=True))
    assert line.startswith("approval-before-supervised-run: FAIL"), line
    assert code == 1


def test_no_run_yet_is_pending(tmp_path):
    line, code = supervised_line(history(tmp_path, run_first=None))
    assert line.startswith("approval-before-supervised-run: PENDING"), line
    assert code == 0
