"""Plant each wrong version and check that the tests catch it (rerun after every change).

    python3 wrong_versions.py

For each wrong version, this copies the code and tests into a temporary folder, changes
one file in exactly the way described, runs the whole test suite there, and reports which
tests failed. A wrong version counts as caught only if at least one test fails. The real
files are never changed. A baseline with no change comes first and must pass.

v1.0's locking design (review CE1) is planted inside tests/test_ce1_race.py itself, and
that test is HELD until PREMORTEM.md is committed (JS4_CONTENTION=1).
"""
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent

WRONG_VERSIONS = [
    ("WV1", "S12 recomputes only the posting count, so a planted summary number passes", "s12_checks.py",
     [('    for k, v in recomputed.items():\n        if summary["counts"].get(k) != v:',
       '    for k, v in recomputed.items():\n        if k == "postings" and summary["counts"].get(k) != v:')]),
    ("WV2", "A claim's cited path is not checked against the claimed posting (review CE3)", "claims.py",
     [('        if str(job.get("id")) != claim["posting_id"]:\n            return',
       '        if False:\n            return')]),
    ("WV3", "Posting text that reads like an instruction is stored outside quoted_untrusted", "watcher.py",
     [('"flags": ["instruction-like text in the posting (stored as data under quoted_untrusted.flagged_text)"] if flagged else []})',
       '"flags": [f"instruction-like text: {m}" for m in flagged]})')]),
    ("WV4", "Suspicious drop BLOCKs: the missing postings' evidence is not kept", "watcher.py",
     [('        for key in diff["not_listed"]:\n            P[key]["facts"].append(',
       '        for key in ([] if diff["suspicious"] else diff["not_listed"]):\n            P[key]["facts"].append(')]),
    ("WV5", "Memory keys mix id types, so every remembered Greenhouse posting looks new", "watcher.py",
     [('        entries.append({"key": f"{board}:{p[\'id\']}",', '        entries.append({"key": f"{board}:{p[\'id\']!r}",')]),
    ("WV6", "A 429 is retried immediately", "watcher.py",
     [('            if r["status"] == 429:\n                raise Stop("unavailable", "HTTP 429: not retried")',
       '            if r["status"] == 429:\n                retry = True\n                continue')]),
]


def copy_project(dest):
    for f in HERE.glob("*.py"):
        if f.name != Path(__file__).name:
            shutil.copy2(f, dest / f.name)
    for d in ("config", "tests"):
        shutil.copytree(HERE / d, dest / d, ignore=shutil.ignore_patterns("__pycache__"))
    shutil.copy2(HERE / "PLAN.md", dest / "PLAN.md")


def run_tests(folder):
    env = {"PYTHONDONTWRITEBYTECODE": "1", "PATH": "/usr/bin:/bin"}
    proc = subprocess.run([sys.executable, "-m", "unittest", "discover", "-s", "tests"], cwd=folder,
                          capture_output=True, text=True, env=env)
    out = proc.stdout + proc.stderr
    failed = sorted(set(re.findall(r"^(?:FAIL|ERROR): (\S+) \(([^)]+)\)", out, re.M)))
    ran = re.search(r"Ran (\d+) tests?", out)
    return proc.returncode, int(ran.group(1)) if ran else 0, [f"{w}.{t}" for t, w in failed], out


def main():
    # The copies must find JS2 and JS3 next to them, as the real folder does.
    with tempfile.TemporaryDirectory() as tmp:
        for name in ("js2-loop-tools-diff", "js3-filter-tool-score"):
            os.symlink(HERE.parent / name, Path(tmp) / name, target_is_directory=True)
        base = Path(tmp) / "baseline"
        base.mkdir()
        copy_project(base)
        code, ran, failed, out = run_tests(base)
        print(f"baseline (no change): {ran} tests, {'all pass' if code == 0 else f'{len(failed)} FAILED'}")
        if code != 0:
            print(out)
            return 1
        caught_all = True
        for key, label, fname, edits in WRONG_VERSIONS:
            folder = Path(tmp) / key
            folder.mkdir()
            copy_project(folder)
            src = (folder / fname).read_text(encoding="utf-8")
            for old, new in edits:
                if src.count(old) != 1:
                    print(f"{key}: could not plant (expected text found {src.count(old)} times)")
                    return 1
                src = src.replace(old, new)
            (folder / fname).write_text(src, encoding="utf-8")
            code, ran, failed, _ = run_tests(folder)
            caught = code != 0 and bool(failed)
            caught_all = caught_all and caught
            print(f"\n{key}: {label}\n  {'CAUGHT' if caught else 'NOT CAUGHT'} - {len(failed)} of {ran} tests failed")
            for name in failed:
                print(f"    {name}")
        print(f"\n{sum(1 for _ in WRONG_VERSIONS) if caught_all else 'NOT all'} of {len(WRONG_VERSIONS)} wrong versions caught"
              + ("" if os.environ.get("JS4_CONTENTION") == "1" else "  (v1.0's lock design: held in tests/test_ce1_race.py)"))
        return 0 if caught_all else 1


if __name__ == "__main__":
    sys.exit(main())
