"""Check that the firewall's code is the same as v1.2's, apart from comments and docstrings.

  python3 evidence/known-limits/same_code_as_v12.py

Written by Claude Code on 2026-12-20, when Shreyash asked for the comments that said more than the
code does (known limit L6) to be corrected (inputs/answers-round4-2026-12-20.md). For every .py
file in mcpfw/, it parses the file as it is now and as it was at v1.2 (commit 91fb5531, read with
git show), removes every docstring, and compares the two syntax trees. Comments that start with #
are never part of a syntax tree, and line numbers are left out of the comparison.

Exit status 0 when every file has the same code as at v1.2, 1 when any file's code differs or a
file was added or removed.
"""

import ast
import os
import subprocess
import sys

V12 = "91fb5531"
HERE = os.path.dirname(os.path.abspath(__file__))
PROJECT = os.path.abspath(os.path.join(HERE, "..", ".."))


def code_only(source):
    """The syntax tree of source, as text, with every docstring removed."""
    tree = ast.parse(source)
    for node in ast.walk(tree):
        if isinstance(node, (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)):
            body = node.body
            if (body and isinstance(body[0], ast.Expr) and isinstance(body[0].value, ast.Constant)
                    and isinstance(body[0].value.value, str)):
                node.body = body[1:] or [ast.Pass()]
    return ast.dump(tree)


def git(*args):
    return subprocess.run(["git", *args], cwd=PROJECT, capture_output=True, text=True, check=True).stdout


def main():
    now = sorted(f for f in os.listdir(os.path.join(PROJECT, "mcpfw")) if f.endswith(".py"))
    then = sorted(os.path.basename(p) for p in git("ls-tree", "--name-only", V12, "mcpfw/").split()
                  if p.endswith(".py"))
    differ = 0
    for name in sorted(set(now) | set(then)):
        rel = f"mcpfw/{name}"
        if name not in then or name not in now:
            print(f"{rel}: {'added' if name not in then else 'removed'} since v1.2")
            differ += 1
            continue
        with open(os.path.join(PROJECT, rel), encoding="utf-8") as f:
            current = f.read()
        old = git("show", f"{V12}:./{rel}")
        if current == old:
            status = "identical to v1.2"
        elif code_only(current) == code_only(old):
            status = "same code as v1.2; only comments or docstrings differ"
        else:
            status = "CODE DIFFERS from v1.2"
            differ += 1
        print(f"{rel}: {status}")
    print()
    print("Every file in mcpfw/ has the same code as v1.2." if not differ
          else f"{differ} file(s) differ in code from v1.2.")
    return 1 if differ else 0


if __name__ == "__main__":
    sys.exit(main())
