"""Plant each FILTER.md wrong version into a temporary copy and show the suite fails. Real code untouched.
Usage: python3 tests/wrong_versions.py
"""
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parents[1]
PLANTS = {
    "1 false-friend substring match": ("filter.py", [
        ('return re.search(r"(?<![A-Za-z])" + re.escape(word) + r"(?![A-Za-z])", text, re.IGNORECASE) is not None',
         'return word.lower() in text.lower()')]),
    "2 wrong ranking (ascending score)": ("filter.py", [
        ('return sorted(by_date, key=lambda s: s["score"], reverse=True)', 'return sorted(by_date, key=lambda s: s["score"])')]),
    "3 no-text posting rejected, not cannot-tell": ("filter.py", [
        ('    if not text.strip():\n        out.update(decision="cannot-tell", reason="no posting text: topics and requirements cannot be checked")\n    elif us is None:',
         '    if us is None:')]),
    "4 entailment collapse (any mention = supported)": ("evidence.py", [
        ('"label": "supported" if role_hits else "insufficient",', '"label": "supported" if any_hits else "insufficient",')]),
}


def suite(tree):
    p = subprocess.run([sys.executable, "-m", "unittest", "discover", "-s", "tests"], cwd=tree, capture_output=True, text=True)
    n = int(re.search(r"Ran (\d+) tests", p.stderr).group(1))
    f = re.search(r"FAILED \((?:failures=(\d+))?(?:, )?(?:errors=(\d+))?", p.stderr)
    return n, sum(int(x) for x in f.groups() if x) if f else 0, sorted(set(re.findall(r"^(?:FAIL|ERROR): (\S+) \((\S+)\)", p.stderr, re.M)))


def main():
    n, bad, _ = suite(ROOT)
    print(f"correct code: {n} tests, {bad} failing")
    ok = bad == 0
    for name, (fname, edits) in PLANTS.items():
        with tempfile.TemporaryDirectory() as d:
            tree = pathlib.Path(d) / "js3"
            shutil.copytree(ROOT, tree, ignore=shutil.ignore_patterns("runs", "__pycache__"))
            (tree / "runs").mkdir()
            src = (tree / fname).read_text()
            for a, b in edits:
                assert a in src, f"plant target missing in {fname}: {a[:60]}"
                src = src.replace(a, b)
            (tree / fname).write_text(src)
            n, bad, which = suite(tree)
        ok &= bad > 0
        print(f"wrong version {name}: {bad} of {n} tests fail -> {'CAUGHT' if bad else 'NOT CAUGHT'}")
        for t, c in which:
            print(f"    {c.split('.', 1)[1]}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
