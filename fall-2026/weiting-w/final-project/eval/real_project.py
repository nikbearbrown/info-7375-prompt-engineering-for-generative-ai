"""Run Stringwatch on real, public Unity projects, and plant errors in their real code.

Projects: two complete public game projects from Unity Technologies, Chop Chop and
Boss Room, each pinned to a commit (PROJECTS below). Only the file types Stringwatch
reads are fetched (sparse checkout); nothing from them is committed here.

    python3 eval/real_project.py            # needs git and network access to github.com

Two measurements:
1. As shipped: every finding on the real code. A shipped game should have few real
   errors, so every finding is checked by hand and is either a real error or a false
   positive.
2. Planted: each string reference the scanner reads in the real code is broken in turn
   (two adjacent letters swapped), one at a time, in a fresh copy. Recall = planted
   errors reported with the right fix.

The runs use the shipped budget in config/budget.json (version 3, CONTRACT.md section
12). For the record, each project is also run once with the version 2 budget, which
stopped at 100 scripts; that gap is why Amendment A2 raised the limits.
Writes eval/results/real-project.json.
"""

from __future__ import annotations

import json
import os
import shutil
import stat
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))

from stringwatch.loop import Agent, Budget  # noqa: E402
from stringwatch.scan import scan  # noqa: E402

#: name, repository, pinned commit, folder holding Assets/ and ProjectSettings/, license
PROJECTS = [
    ("chop-chop", "https://github.com/UnityTechnologies/open-project-1.git",
     "608eac98df29cd97821a6115cd52dfb9027345b1", "UOP1_Project", "Apache-2.0"),
    ("boss-room",
     "https://github.com/Unity-Technologies/com.unity.multiplayer.samples.coop.git",
     "1299ba4fc97d83b634e7d32a86c438ba668d7f9c", "", "Unity Companion License"),
]
PATTERNS = ["*.cs", "*.controller", "*.shader", "*.shadergraph", "*.inputactions",
            "TagManager.asset"]
BUDGET_V2 = Budget(tool_calls=200, scripts=100, model_calls=10, seconds=120)


def fetch(dest: Path, repo: str, commit: str, subdir: str) -> Path:
    prefix = f"/{subdir}" if subdir else ""
    subprocess.run(["git", "clone", "--filter=blob:none", "--no-checkout", "--quiet",
                    repo, str(dest)], check=True)
    subprocess.run(["git", "-C", str(dest), "sparse-checkout", "set", "--no-cone",
                    *[f"{prefix}/**/{p}" for p in PATTERNS]], check=True)
    subprocess.run(["git", "-C", str(dest), "checkout", "--quiet", commit], check=True)
    return dest / subdir if subdir else dest


def _rmtree(path: Path) -> None:
    """Delete a folder, including git's read-only files (Windows refuses those otherwise).

    Found in the stranger run: on Windows the run stopped with PermissionError here.
    """
    def unlock(func, p, _exc):
        os.chmod(p, stat.S_IWRITE)
        func(p)
    if sys.version_info >= (3, 12):
        shutil.rmtree(path, onexc=unlock)
    else:
        shutil.rmtree(path, onerror=unlock)


def swap(name: str) -> str | None:
    """Swap the two letters in the middle of the name; None if that changes nothing."""
    i = len(name) // 2
    if len(name) < 4 or name[i - 1] == name[i]:
        return None
    return name[:i - 1] + name[i] + name[i - 1] + name[i + 1:]


def measure(name, repo, commit, subdir, license_) -> dict:
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        project = fetch(Path(tmp) / "repo", repo, commit, subdir)
        shipped = Agent(project, Path(tmp) / "out").run()
        old_budget = Agent(project, Path(tmp) / "out-v2", budget=BUDGET_V2).run()

        # every literal reference the scanner reads, with its file
        refs = []
        for path in sorted((project / "Assets").rglob("*.cs")):
            for r in scan(path.read_text(encoding="utf-8", errors="replace")):
                if r.literal and r.kind != "skipped_unknown_receiver":
                    refs.append((path, r))

        planted = []
        for path, r in refs:
            wrong = swap(r.name)
            if wrong is None or shipped.index.defines(r.kind, wrong):
                continue
            copy = Path(tmp) / "planted"
            if copy.exists():
                _rmtree(copy)
            shutil.copytree(project, copy, ignore=shutil.ignore_patterns(".git"))
            target = copy / path.relative_to(project)
            lines = target.read_text(encoding="utf-8", errors="replace").split("\n")
            # change it on the line the scanner found it, not the first match in the file
            if f'"{r.name}"' not in lines[r.line - 1]:
                continue   # read through a constant declared on another line
            lines[r.line - 1] = lines[r.line - 1].replace(f'"{r.name}"', f'"{wrong}"', 1)
            target.write_text("\n".join(lines), encoding="utf-8")
            state = Agent(copy, Path(tmp) / "out-p").run()
            rel = path.relative_to(project).as_posix()
            hits = [f for f in state.findings if f["file"] == rel and f["name"] == wrong]
            planted.append({
                "file": rel, "kind": r.kind, "original": r.name, "planted": wrong,
                "reported": bool(hits), "fix": hits[0]["fix"] if hits else None,
                "fix_right": bool(hits) and hits[0]["fix"] == r.name,
                "other_new_findings": len(state.findings) - len(shipped.findings)
                - len(hits),
            })

        _rmtree(Path(tmp) / "repo")   # git's read-only files, before the folder is removed

    return {
        "project": name, "source": f"{repo}@{commit}", "license": license_,
        "shipped": {
            "exit": shipped.exit, "scripts": len(shipped.scripts_checked),
            "budget_used": shipped.used,
            "index_sizes": {k: len(v) for k, v in shipped.index.names.items()},
            "references_read": len(refs),
            "findings": shipped.findings, "not_checked": shipped.skipped,
        },
        "budget_v2": {"exit": old_budget.exit, "detail": old_budget.exit_detail,
                      "scripts": len(old_budget.scripts_checked)},
        "planted": {
            "tried": len(planted),
            "reported": sum(p["reported"] for p in planted),
            "fix_right": sum(p["fix_right"] for p in planted),
            "cases": planted,
        },
    }


def main() -> int:
    results = [measure(*p) for p in PROJECTS]
    out = HERE / "results" / "real-project.json"
    out.write_text(json.dumps(results, indent=2) + "\n")
    for result in results:
        report(result)
    return 0


def report(result: dict) -> None:
    s, p = result["shipped"], result["planted"]
    print(f"== {result['project']} ({result['license']})")
    print(f"shipped: {s['scripts']} scripts, {s['references_read']} references read, "
          f"{len(s['findings'])} findings, {len(s['not_checked'])} calls not checked")
    print(f"exit {s['exit']}, budget used {s['budget_used']}")
    print(f"budget v2 (before A2): exit {result['budget_v2']['exit']} after "
          f"{result['budget_v2']['scripts']} scripts")
    print(f"planted: {p['reported']}/{p['tried']} reported, {p['fix_right']}/{p['tried']} "
          "with the right fix")
    for c in p["cases"]:
        if not c["fix_right"]:
            print("  missed or wrong fix:", c)
    for f in s["findings"]:
        print("  finding on shipped code:", f["file"], f["line"], f["kind"], f["name"],
              f["verdict"], f["fix"])


if __name__ == "__main__":
    sys.exit(main())
