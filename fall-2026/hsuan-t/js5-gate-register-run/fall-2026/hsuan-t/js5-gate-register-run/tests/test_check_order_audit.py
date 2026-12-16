"""check_order.py's prediction-before-review line: on scratch git histories and on this repository."""

import os
import re
import subprocess
import sys
from pathlib import Path

JS5_DIR = Path(__file__).resolve().parents[1]
JS5 = "fall-2026/hsuan-t/js5-gate-register-run"
CHECK_ORDER = JS5_DIR / "check_order.py"
NOTE = "docs/09-audit-note.md"
RAW = "audit/reviewer-raw.txt"
LINE = "prediction-before-review: "
NOTE_TEXT = "# 09\n\n## Prediction\n\nThe reviewer will flag the small set.\n\n## Gap Account\n\nPENDING\n"
RAW_TEXT = "Reviewer output, 2026-01-03\n1. The set is small.\n"


def git(repo: Path, *args: str, when: str = "2026-01-01T10:00:00 +0000") -> str:
    env = {**os.environ, "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1",
           "GIT_AUTHOR_NAME": "test", "GIT_AUTHOR_EMAIL": "test@example.invalid",
           "GIT_COMMITTER_NAME": "test", "GIT_COMMITTER_EMAIL": "test@example.invalid",
           "GIT_AUTHOR_DATE": when, "GIT_COMMITTER_DATE": when}
    return subprocess.run(["git", "-c", "commit.gpgsign=false", "-c", "core.hooksPath=" + os.devnull, *args],
                          cwd=repo, env=env, check=True, capture_output=True, text=True).stdout.strip()


def history(tmp_path: Path, order: str) -> Path:
    """Commit the Prediction and the reviewer output together, prediction first or review first."""
    repo = tmp_path / "repo"
    (repo / JS5).mkdir(parents=True)
    git(repo, "init", "-q")
    (repo / JS5 / "check_order.py").write_bytes(CHECK_ORDER.read_bytes())
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", "base")
    steps = [(NOTE, NOTE_TEXT), (RAW, RAW_TEXT)]
    if order == "review_first":
        steps.reverse()
    for i, (rel, text) in enumerate(steps):
        path = repo / JS5 / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        if order != "same":
            git(repo, "add", "-A")
            git(repo, "commit", "-q", "-m", rel, when=f"2026-01-0{i + 2}T10:00:00 +0000")
    if order == "same":
        git(repo, "add", "-A")
        git(repo, "commit", "-q", "-m", "together")
    return repo


def review_line(root: Path) -> tuple[str, int]:
    result = subprocess.run([sys.executable, str(root / JS5 / "check_order.py")],
                            cwd=root, capture_output=True, text=True, timeout=120)
    lines = [ln for ln in result.stdout.splitlines() if ln.startswith(LINE)]
    assert lines, result.stdout + result.stderr
    return lines[0], result.returncode


def test_same_commit_passes_and_says_order_not_provable(tmp_path):
    repo = history(tmp_path, "same")
    line, code = review_line(repo)
    short = git(repo, "rev-parse", "--short=7", "HEAD")
    assert line == (f"{LINE}PASS (same commit {short}; order not provable from git history, "
                    "see docs/09-audit-note.md Gap Account)")
    assert code != 1  # the order line stays PENDING (exit 2) here; only a FAIL exits 1


def test_prediction_strictly_first_passes_without_same_commit(tmp_path):
    line, code = review_line(history(tmp_path, "prediction_first"))
    assert line.startswith(LINE + "PASS") and "same commit" not in line
    assert code != 1  # the order line stays PENDING (exit 2) here; only a FAIL exits 1


def test_review_first_fails(tmp_path):
    line, code = review_line(history(tmp_path, "review_first"))
    assert line.startswith(LINE + "FAIL")
    assert code == 1


def section(text: str, name: str) -> str:
    match = re.search(rf"^## {name}\s*$(.*?)(?=^## |\Z)", text, re.MULTILINE | re.DOTALL)
    return match.group(1) if match else ""


def test_audit_prediction_not_after_review_and_table_judged():
    root = Path(git(JS5_DIR, "rev-parse", "--show-toplevel"))
    note = (JS5_DIR / NOTE).read_text(encoding="utf-8")
    assert section(note, "Prediction").strip(), "the Prediction section is empty"
    assert git(root, "ls-files", "--", f"{JS5}/{RAW}"), "reviewer-raw.txt is not tracked by git"
    assert re.search(r"\b\d{4}-\d{2}-\d{2}\b", (JS5_DIR / RAW).read_text(encoding="utf-8"))
    table = [ln.strip() for ln in (JS5_DIR / "audit/REVIEW_TABLE.md").read_text(encoding="utf-8").splitlines()
             if ln.strip().startswith("|") and not re.match(r"^\|\s*-", ln.strip())]
    assert len(table) > 1, "REVIEW_TABLE.md has no rows"
    # Find the verdict column by its header, like verify_signoff.py does: the table may gain
    # columns (e.g. a "Why" column after the verdict), so the last column is not always the verdict.
    header = [c.strip() for c in table[0].strip("|").split("|")]
    col = next((i for i, c in enumerate(header) if "Real issue / False positive" in c), None)
    assert col is not None, "REVIEW_TABLE.md has no 'Real issue / False positive' column"
    for row in table[1:]:
        cells = [c.strip() for c in row.strip("|").split("|")]
        assert len(cells) > col and cells[col] in ("PENDING", "Real issue", "False positive"), row
    line, _ = review_line(root)
    assert not line.startswith(LINE + "FAIL"), line
