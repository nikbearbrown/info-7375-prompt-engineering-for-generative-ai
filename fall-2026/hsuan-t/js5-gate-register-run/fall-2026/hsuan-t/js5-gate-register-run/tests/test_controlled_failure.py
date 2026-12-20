"""C4 controlled failure, replayed from fixtures so it runs without git history or the scratch run.

fixtures/controlled_failure/ holds the two decisions.jsonl files failure/controlled_failure.py
wrote: the planted run (gate/screen.py with the location/authorization rule off) and the run after
the fix. The skip-rate check must FAIL on the first and PASS on the second, and must never
import gate/screen.py, the module whose bug it is meant to catch.
"""

import ast
import importlib
import re
import shutil
import subprocess
import sys
from pathlib import Path

JS5_DIR = Path(__file__).resolve().parents[1]
# Import the JS5 folder directly, so the tests also collect when conftest.py is not loaded.
if str(JS5_DIR) not in sys.path:
    sys.path.insert(0, str(JS5_DIR))
verify_checks = importlib.import_module("verify_checks")
JS5 = "fall-2026/hsuan-t/js5-gate-register-run"
FIXTURES = Path(__file__).resolve().parent / "fixtures" / "controlled_failure"
PREDICTION = JS5_DIR / "failure" / "PREDICTION.md"
PRODUCING = "gate.screen"
MODULE_PATH = re.compile(r"[\w./-]+\.py\b")
HEADING = re.compile(r"^\s{0,3}(#{1,6})\s")


def scratch_root(tmp_path: Path, decisions: str, rate: str) -> Path:
    """A minimal repository layout holding one run, the eval labels and a report for that run."""
    js5 = tmp_path / JS5
    run = js5 / "runs" / "eval-replay"
    run.mkdir(parents=True)
    shutil.copy2(FIXTURES / decisions, run / "decisions.jsonl")
    (js5 / "eval").mkdir()
    shutil.copy2(JS5_DIR / "eval" / "postings.jsonl", js5 / "eval" / "postings.jsonl")
    shutil.copy2(JS5_DIR / "recompute_skip.py", js5 / "recompute_skip.py")
    (js5 / "EVAL_REPORT.md").write_text(
        f"# EVAL_REPORT\n\nRun: `runs/eval-replay/decisions.jsonl`\n\nSkip rate: {rate}\n", encoding="utf-8")
    return tmp_path


def test_check_fails_on_the_planted_run(tmp_path):
    # The report is written from the planted run, so the rate matches and clears 0.50;
    # only the hand-written labels can show that e05 and e06 should have been skipped.
    status, why = verify_checks.check_skip_rate(scratch_root(tmp_path, "planted-decisions.jsonl", "0.50"))
    assert status == "FAIL", why
    assert "e05" in why and "e06" in why, why


def test_check_passes_after_the_fix(tmp_path):
    status, why = verify_checks.check_skip_rate(scratch_root(tmp_path, "fixed-decisions.jsonl", "0.75"))
    assert status == "PASS", why


def imported_names(path: Path) -> set[str]:
    names = set()
    for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
        if isinstance(node, ast.Import):
            names.update(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom):
            module = node.module or ""
            names.add(module)
            names.update(f"{module}.{alias.name}" if module else alias.name for alias in node.names)
        elif isinstance(node, ast.Call) and node.args and isinstance(node.args[-1], ast.Constant):
            # importlib.import_module("x"), __import__("x") and verify_checks._module(root, "x").
            func = node.func
            name = func.attr if isinstance(func, ast.Attribute) else getattr(func, "id", "")
            if name in ("import_module", "__import__", "_module") and isinstance(node.args[-1].value, str):
                names.add(node.args[-1].value)
    return names


def test_check_is_independent():
    for module in ("verify_checks.py", "recompute_skip.py"):
        bad = [n for n in imported_names(JS5_DIR / module)
               if n == PRODUCING or n.startswith(PRODUCING + ".") or n.split(".")[-1] == "screen"]
        assert not bad, f"{module} imports the module that produces the failure: {bad}"


def section(lines: list[str], heading: str) -> str | None:
    for i, line in enumerate(lines):
        m = HEADING.match(line)
        if m and heading.lower() in line.lower():
            body = []
            for nxt in lines[i + 1:]:
                n = HEADING.match(nxt)
                if n and len(n.group(1)) <= len(m.group(1)):
                    break
                body.append(nxt)
            return "\n".join(body)
    return None


def test_prediction_still_names_both_modules():
    assert PREDICTION.is_file(), f"{PREDICTION} is missing"
    tracked = subprocess.run(["git", "ls-files", "--", "failure/PREDICTION.md"], cwd=JS5_DIR,
                             capture_output=True, text=True)
    assert tracked.returncode == 0 and tracked.stdout.strip(), f"{PREDICTION} is not tracked by git"
    lines = PREDICTION.read_text(encoding="utf-8").splitlines()
    for heading in ("Failure looks like", "Independent check that catches it"):
        body = section(lines, heading)
        assert body is not None, f"no {heading!r} section"
        assert body.strip(), f"the {heading!r} section is empty"
        assert MODULE_PATH.search(body), f"the {heading!r} section names no module path"
