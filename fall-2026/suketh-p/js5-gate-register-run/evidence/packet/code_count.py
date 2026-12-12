"""Count the Python in the JS5 folder by who wrote it, and run pycodestyle over it.

Claude Code wrote this on 2026-12-11 for the artifact brief's student-versus-external code estimate
and its PEP 8 style declaration. Run it from the JS5 folder with `python3 -I`. It writes nothing.
Who wrote which file comes from SOURCES.md and the earlier assignments' SOURCES.md files, not from
anything this script can see.
"""
import subprocess
import sys
from pathlib import Path

STUDENT = ["tests/test_gate_student.py", "tests/test_review_empty_board.py"]


def main():
    files = sorted(p.as_posix() for p in Path(".").rglob("*.py") if "__pycache__" not in p.parts)
    lines = {name: len(Path(name).read_text(encoding="utf-8").splitlines()) for name in files}
    student = sum(lines[name] for name in STUDENT)
    print(f"Python files in this folder: {len(files)}")
    print(f"lines in them: {sum(lines.values())}")
    for name in STUDENT:
        print(f"  {name}: {lines[name]} lines")
    print(f"the student's two test files: {student} lines")
    print(f"the rest, Claude Code's: {sum(lines.values()) - student} lines")
    version = subprocess.run([sys.executable, "-m", "pycodestyle", "--version"], capture_output=True, text=True)
    print(f"pycodestyle version: {version.stdout.strip()}")
    for limit, label in ((79, "defaults"), (120, "--max-line-length=120")):
        found = subprocess.run([sys.executable, "-m", "pycodestyle", f"--max-line-length={limit}", *files],
                               capture_output=True, text=True).stdout.splitlines()
        codes = {}
        for line in found:
            code = line.split()[1]
            codes[code] = codes.get(code, 0) + 1
        print(f"pycodestyle, {label}: {len(found)} issues")
        print(f"  of them E501 (over {limit}): {codes.get('E501', 0)}")
        print("  by code: " + ", ".join(f"{code} {count}" for code, count in sorted(codes.items())))


if __name__ == "__main__":
    main()
