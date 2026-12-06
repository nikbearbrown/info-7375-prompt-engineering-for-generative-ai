"""The plan gate, in code (Mode Build lesson: a gate described or run by hand does not count).

run.py refuses to run unless:
  G-PLAN      PLAN.md has no unfilled [ARUNDHATI] marker, and PLAN.md is committed with no local edits.
  G-PREMORTEM (only for the premortem trigger) PREMORTEM.md's prediction has no [ARUNDHATI] marker and is committed.
Tests call these with a folder path, so they can be checked without git by passing require_commit=False.
"""
import subprocess
from pathlib import Path

MARKER = "**[ARUNDHATI]**"


class GateClosed(RuntimeError):
    pass


def _committed_clean(path):
    p = Path(path)
    try:
        logged = subprocess.run(["git", "log", "-1", "--format=%h", "--", p.name], cwd=p.parent,
                                capture_output=True, text=True, check=True).stdout.strip()
        dirty = subprocess.run(["git", "status", "--porcelain", "--", p.name], cwd=p.parent,
                               capture_output=True, text=True, check=True).stdout.strip()
    except (OSError, subprocess.CalledProcessError) as e:
        return None, f"git unavailable: {e}"
    if not logged:
        return None, f"{p.name} has never been committed"
    if dirty:
        return logged, f"{p.name} has uncommitted edits"
    return logged, None


def check_doc(path, section_end=None, require_commit=True):
    p = Path(path)
    if not p.exists():
        raise GateClosed(f"{p.name} missing")
    text = p.read_text()
    if section_end and section_end in text:
        text = text.split(section_end)[0]
    if MARKER in text:
        raise GateClosed(f"{p.name}: {text.count(MARKER)} section(s) still marked {MARKER}")
    if require_commit:
        commit, problem = _committed_clean(p)
        if problem:
            raise GateClosed(problem)
        return commit
    return None


def plan_gate(folder, require_commit=True):
    return check_doc(Path(folder) / "PLAN.md", require_commit=require_commit)


def premortem_gate(folder, require_commit=True):
    return check_doc(Path(folder) / "PREMORTEM.md", section_end="## Trigger", require_commit=require_commit)
