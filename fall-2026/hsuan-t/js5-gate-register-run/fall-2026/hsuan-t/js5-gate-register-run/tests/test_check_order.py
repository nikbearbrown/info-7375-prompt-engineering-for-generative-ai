"""check_order.py judged on real git histories built in a scratch folder.

Each test runs `git init` in pytest's tmp_path, commits APPROVAL.md, REGISTER.md
and gate/ in a chosen order, then runs a copy of check_order.py inside that repo.
"""

import os
import shutil
import subprocess
import sys
from pathlib import Path

JS5 = "fall-2026/hsuan-t/js5-gate-register-run"
CHECK_ORDER = Path(__file__).resolve().parents[1] / "check_order.py"
SECTIONS = ("Data", "Owners", "Never", "People", "Deferral")
FIRST, SECOND, THIRD = "2026-01-01T10:00:00 +0000", "2026-01-02T10:00:00 +0000", "2026-01-03T10:00:00 +0000"


def git(repo: Path, *args: str, when: str | None = None) -> None:
    env = {**os.environ,
           "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1",
           "GIT_AUTHOR_NAME": "test", "GIT_AUTHOR_EMAIL": "test@example.invalid",
           "GIT_COMMITTER_NAME": "test", "GIT_COMMITTER_EMAIL": "test@example.invalid"}
    if when:
        env["GIT_AUTHOR_DATE"] = env["GIT_COMMITTER_DATE"] = when
    subprocess.run(["git", "-c", "commit.gpgsign=false", "-c", "core.hooksPath=" + os.devnull, *args],
                   cwd=repo, env=env, check=True, capture_output=True, text=True)


def scratch_repo(tmp_path: Path) -> Path:
    repo = tmp_path / "repo"
    (repo / JS5 / "gate").mkdir(parents=True)
    git(repo, "init", "-q")
    shutil.copy2(CHECK_ORDER, repo / JS5 / "check_order.py")
    return repo


def commit_docs(repo: Path, when: str, sections=SECTIONS) -> None:
    js5 = repo / JS5
    (js5 / "APPROVAL.md").write_text("# Approval\n\nApproved scope.\n", encoding="utf-8")
    body = "# Register\n\n" + "".join(f"## {name}\n\n{name} notes.\n\n" for name in sections)
    (js5 / "REGISTER.md").write_text(body, encoding="utf-8")
    git(repo, "add", f"{JS5}/APPROVAL.md", f"{JS5}/REGISTER.md")
    git(repo, "commit", "-q", "-m", "approval and register", when=when)


def commit_gate(repo: Path, when: str) -> None:
    (repo / JS5 / "gate" / "__init__.py").write_text('"""Approval gate."""\n', encoding="utf-8")
    git(repo, "add", f"{JS5}/gate/__init__.py")
    git(repo, "commit", "-q", "-m", "gate code", when=when)


def run_check(repo: Path) -> tuple[str, int]:
    result = subprocess.run([sys.executable, str(repo / JS5 / "check_order.py")],
                            cwd=repo, capture_output=True, text=True, timeout=60)
    assert "Traceback" not in result.stderr, result.stderr
    lines = [line for line in result.stdout.splitlines() if line.startswith("order: ")]
    assert lines, result.stdout
    return lines[0], result.returncode


def test_gate_committed_before_approval_and_register_is_fail(tmp_path):
    repo = scratch_repo(tmp_path)
    commit_gate(repo, FIRST)
    commit_docs(repo, SECOND)
    line, code = run_check(repo)
    assert line.startswith("order: FAIL"), line
    assert code == 1


def test_approval_and_register_committed_before_gate_is_pass(tmp_path):
    repo = scratch_repo(tmp_path)
    commit_docs(repo, FIRST)
    commit_gate(repo, SECOND)
    line, code = run_check(repo)
    assert line.startswith("order: PASS"), line
    assert code == 0


def test_no_approval_yet_is_pending(tmp_path):
    repo = scratch_repo(tmp_path)
    (repo / "README.md").write_text("scratch\n", encoding="utf-8")
    git(repo, "add", "README.md")
    git(repo, "commit", "-q", "-m", "start", when=FIRST)
    line, code = run_check(repo)
    assert line.startswith("order: PENDING"), line
    assert code == 2


def test_documents_without_gate_code_is_pending(tmp_path):
    repo = scratch_repo(tmp_path)
    commit_docs(repo, FIRST)
    line, code = run_check(repo)
    assert line.startswith("order: PENDING") and "no gate code" in line, line
    assert code == 2


def test_gate_older_in_history_with_a_later_clock_is_fail(tmp_path):
    # Gate committed first in history, but its timestamp is later than the documents commit.
    repo = scratch_repo(tmp_path)
    commit_gate(repo, SECOND)
    commit_docs(repo, FIRST)
    line, code = run_check(repo)
    assert line.startswith("order: FAIL"), line
    assert code == 1


def test_gate_on_a_branch_without_the_documents_is_fail(tmp_path):
    # The gate commit is newer by the clock but sits on a side branch that never had the documents.
    repo = scratch_repo(tmp_path)
    (repo / "README.md").write_text("scratch\n", encoding="utf-8")
    git(repo, "add", "README.md")
    git(repo, "commit", "-q", "-m", "start", when=FIRST)
    git(repo, "checkout", "-q", "-b", "side")
    commit_gate(repo, THIRD)
    git(repo, "checkout", "-q", "-")
    commit_docs(repo, SECOND)
    git(repo, "merge", "-q", "--no-ff", "--no-edit", "-m", "merge side", "side", when=THIRD)
    line, code = run_check(repo)
    assert line.startswith("order: FAIL"), line
    assert code == 1


def commit_prediction(repo: Path, when: str) -> str:
    (repo / JS5 / "failure").mkdir(exist_ok=True)
    (repo / JS5 / "failure" / "PREDICTION.md").write_text("# Prediction\n", encoding="utf-8")
    git(repo, "add", f"{JS5}/failure/PREDICTION.md")
    git(repo, "commit", "-q", "-m", "prediction", when=when)
    return subprocess.run(["git", "rev-parse", "HEAD"], cwd=repo, capture_output=True, text=True).stdout.strip()


def commit_trigger(repo: Path, recorded: str, when: str) -> str:
    folder = repo / JS5 / "failure" / "evidence"
    folder.mkdir(exist_ok=True)
    (folder / "01-trigger.txt").write_text(f"SEEDED 2026-01-04T10:00:00Z\n{recorded}\n", encoding="utf-8")
    git(repo, "add", f"{JS5}/failure/evidence")
    git(repo, "commit", "-q", "-m", "evidence " + recorded[:8], when=when)
    return subprocess.run(["git", "rev-parse", "HEAD"], cwd=repo, capture_output=True, text=True).stdout.strip()


def prediction_line(repo: Path) -> tuple[str, int]:
    result = subprocess.run([sys.executable, str(repo / JS5 / "check_order.py")],
                            cwd=repo, capture_output=True, text=True, timeout=60)
    lines = [line for line in result.stdout.splitlines() if line.startswith("prediction-before-trigger: ")]
    assert lines, result.stdout
    return lines[0], result.returncode


def test_prediction_before_trigger_is_pending_without_evidence(tmp_path):
    repo = scratch_repo(tmp_path)
    commit_docs(repo, FIRST)
    commit_gate(repo, SECOND)
    line, code = prediction_line(repo)
    assert line.startswith("prediction-before-trigger: PENDING"), line
    assert code == 0


def test_prediction_committed_before_the_evidence_is_pass(tmp_path):
    repo = scratch_repo(tmp_path)
    commit_docs(repo, FIRST)
    commit_gate(repo, SECOND)
    commit_trigger(repo, commit_prediction(repo, THIRD), THIRD)
    line, code = prediction_line(repo)
    assert line.startswith("prediction-before-trigger: PASS"), line
    assert code == 0


def test_prediction_recorded_as_the_first_evidence_commit_or_missing_is_fail(tmp_path):
    repo = scratch_repo(tmp_path)
    commit_docs(repo, FIRST)
    commit_gate(repo, SECOND)
    commit_prediction(repo, THIRD)
    first = commit_trigger(repo, "not recorded yet", THIRD)
    commit_trigger(repo, first, THIRD)
    line, code = prediction_line(repo)
    assert line.startswith("prediction-before-trigger: FAIL"), line
    assert code == 1
    commit_trigger(repo, "deadbeef" * 5, THIRD)
    line, code = prediction_line(repo)
    assert line.startswith("prediction-before-trigger: FAIL"), line
    assert code == 1


def test_register_missing_a_section_is_fail(tmp_path):
    repo = scratch_repo(tmp_path)
    commit_docs(repo, FIRST, sections=SECTIONS[:-1])
    commit_gate(repo, SECOND)
    line, code = run_check(repo)
    assert line.startswith("order: FAIL") and "Deferral" in line, line
    assert code == 1
