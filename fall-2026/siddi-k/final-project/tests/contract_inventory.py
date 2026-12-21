"""The test inventory in CONTRACT.md, built from the test files and git (review finding 9; Siddi, D22: "Separate the
original 83 pre-implementation tests from subsequent additions. Update the current totals ... and preserve the original
development history").

    python tests/contract_inventory.py           rewrite the block between the inventory markers in CONTRACT.md (git)
    python tests/contract_inventory.py --check   exit 1 if that block and the test files disagree (no git needed)

A test is named Class.method. "Before implementation" means present at commit 45f59457 (2026-12-17 20:23 ET), the last
commit of contract tests before any implementation; the JS5 baseline is what was copied at ad56ef0f. Every later test
is listed with the commit that first added it. tests/test_contract_inventory.py runs the check, so the tables cannot
silently go out of date again. This file lives in tests/, not tools/, because it runs git and the D5 source scan
allows no agent code to start programs.
"""
from __future__ import annotations

import ast
import re
import subprocess
import sys
from pathlib import Path

PROJECT = Path(__file__).resolve().parent.parent
TESTS = PROJECT / "tests"
CONTRACT = PROJECT / "CONTRACT.md"
BASELINE, BEFORE_IMPLEMENTATION = "ad56ef0f", "45f59457"
START, END = "<!-- inventory:start -->", "<!-- inventory:end -->"


def tests_in(src: str) -> list[str]:
    out = []
    for c in ast.parse(src).body:
        if isinstance(c, ast.ClassDef):
            out += [f"{c.name}.{f.name}" for f in c.body
                    if isinstance(f, (ast.FunctionDef, ast.AsyncFunctionDef)) and f.name.startswith("test")]
    return out


def current() -> dict[str, list[str]]:
    return {p.name: tests_in(p.read_text(encoding="utf-8")) for p in sorted(TESTS.glob("test_*.py"))}


def _git(*args) -> str:
    return subprocess.run(["git", *args], cwd=PROJECT, capture_output=True, text=True, encoding="utf-8",
                          check=True).stdout


def at(commit: str) -> dict[str, list[str]]:
    names = [n for n in _git("ls-tree", "--name-only", commit, "tests/").split() if n.split("/")[-1].startswith("test_")]
    return {n.split("/")[-1]: tests_in(_git("show", f"{commit}:./tests/{n.split('/')[-1]}")) for n in names
            if n.endswith(".py")}


def first_commit(file: str, method: str) -> str:
    log = _git("log", "--reverse", "--format=%h %cd", "--date=format:%m-%d %H:%M", "-S", f"def {method}(",
               "--", f"tests/{file}").splitlines()
    return log[0] if log else "?"


def block() -> str:
    now, base, pre = current(), at(BASELINE), at(BEFORE_IMPLEMENTATION)
    rows, added = [], []
    for f, names in now.items():
        b = [n for n in names if n in base.get(f, [])]
        p = [n for n in names if n in pre.get(f, []) and n not in b]
        later = [n for n in names if n not in b and n not in p]
        rows.append(f"| `tests/{f}` | {len(names)} | {len(b)} | {len(p)} | {len(later)} |")
        added += [(f, n, first_commit(f, n.split(".")[1])) for n in later]
    gone = [(f, n) for src in (base, pre) for f, names in src.items() for n in names if n not in now.get(f, [])]
    tot = lambda i: sum(int(r.split("|")[i].strip()) for r in rows)
    out = [START, "",
           "Built by `python tests/contract_inventory.py` from the test files and git; checked by",
           "`tests/test_contract_inventory.py`. Before implementation = present at `45f59457` (2026-12-17 20:23 ET).",
           "", "| File | Tests now | JS5 baseline (`ad56ef0f`) | Contract, before implementation (`45f59457`) | Added later |",
           "|---|---|---|---|---|", *rows, f"| **Total** | **{tot(2)}** | **{tot(3)}** | **{tot(4)}** | **{tot(5)}** |", "",
           "Tests added after implementation began, with the commit that first added each (date, ET):", "",
           "| File | Test | First commit |", "|---|---|---|"]
    out += [f"| `{f}` | `{n}` | `{c}` |" for f, n, c in added]
    if gone:
        out += ["", "Tests present before implementation and no longer in the files:", ""]
        out += [f"- `{f}`: `{n}`" for f, n in gone]
    out += ["", END]
    return "\n".join(out)


def check() -> list[str]:
    """Problems between the inventory block in CONTRACT.md and the test files; empty if they agree."""
    text = CONTRACT.read_text(encoding="utf-8")
    if START not in text or END not in text:
        return ["CONTRACT.md has no inventory block"]
    inv = text.split(START, 1)[1].split(END, 1)[0]
    problems = []
    counts = {m.group(1): int(m.group(2)) for m in re.finditer(r"^\| `tests/(test_[^`]+)` \| (\d+) \|", inv, re.M)}
    listed = set(re.findall(r"^\| `(test_[^`]+\.py)` \| `([^`]+)` \|", inv, re.M))
    now = current()
    for f, names in now.items():
        if counts.get(f) != len(names):
            problems.append(f"{f}: the inventory says {counts.get(f)} tests, the file has {len(names)}")
    problems += [f"{f}: in the inventory but not in tests/" for f in counts if f not in now]
    problems += [f"{f}: {n} is listed as added but is not in the file" for f, n in listed if n not in now.get(f, [])]
    total_added = sum(int(x) for x in re.findall(r"^\| `tests/test_[^`]+` \| \d+ \| \d+ \| \d+ \| (\d+) \|", inv, re.M))
    if total_added != len(listed):
        problems.append(f"{total_added} tests are counted as added later, but {len(listed)} are listed by name")
    return problems


if __name__ == "__main__":
    if "--check" in sys.argv:
        bad = check()
        print("\n".join(bad) or "inventory matches the test files")
        raise SystemExit(1 if bad else 0)
    text = CONTRACT.read_text(encoding="utf-8")
    new = block()
    text = (text.split(START, 1)[0] + new + text.split(END, 1)[1]) if START in text else text.rstrip("\n") + "\n\n" + new + "\n"
    CONTRACT.write_text(text, encoding="utf-8", newline="\n")
    print(f"wrote the inventory block in {CONTRACT.name}")
