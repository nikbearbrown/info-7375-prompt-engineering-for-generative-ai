"""Statement sweep for the code written in JS5: replace each simple statement of a module with
`pass`, one at a time, in a temporary copy of the JS5 folder; rerun that module's tests; and
report whether any test failed ("caught") or none did ("SURVIVED"). Docstrings are skipped.
The real files are never changed.

mutate_checks.py and mutate_postingfacts.py switch off named rules: a condition, a pattern, a
phrase. This sweep asks a blunter question of every statement: does any test need it?

A changed module can do what its tests never let it do. jobwatch/lookup.py falls back to the
real network when a caller passes no fake, so every test run here has the network blocked
twice: in Python (a sitecustomize that makes every socket connection fail) and, where macOS
sandbox-exec exists, by the operating system. Each run also has a 60-second limit: a
statement whose removal makes a loop run forever is reported as "timed out", and counts as
caught, because the tests cannot finish without it. Before the sweep, each module's tests must
pass unchanged under the same blocks, or the sweep stops.

Usage, from the JS5 folder:  python3 -B evidence/test-runs/sweep_statements.py"""

import ast
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SECONDS = 60

MODULES = {
    "jobwatch/lookup.py": "tests.test_lookup",
    "jobwatch/postingfacts.py": "tests.test_postingfacts",
    "checks/validate_packet.py": "tests.test_validate_packet",
    "checks/packet_links.py": "tests.test_packet_links",
    "checks/claim_graph.py": "tests.test_claim_graph",
}

SIMPLE = (ast.Assign, ast.AugAssign, ast.AnnAssign, ast.Expr, ast.Return, ast.Raise, ast.Continue,
          ast.Break, ast.Import, ast.ImportFrom, ast.Assert, ast.Delete)

NO_NETWORK = '''import socket


def _blocked(*args, **kwargs):
    raise OSError("network blocked for the statement sweep")


socket.socket.connect = _blocked
socket.socket.connect_ex = _blocked
socket.create_connection = _blocked
socket.getaddrinfo = _blocked
'''
SANDBOX = ["sandbox-exec", "-p", "(version 1)(allow default)(deny network*)"]


def statements(source):
    """The simple statements of a module, docstrings left out, in source order."""
    found = [node for node in ast.walk(ast.parse(source))
             if isinstance(node, SIMPLE)
             and not (isinstance(node, ast.Expr) and isinstance(node.value, ast.Constant)
                      and isinstance(node.value.value, str))]
    return sorted(found, key=lambda node: (node.lineno, node.col_offset))


def without(data, line_starts, node):
    """The module's bytes with this statement replaced by `pass` (ast offsets are UTF-8 bytes)."""
    start = line_starts[node.lineno - 1] + node.col_offset
    end = line_starts[node.end_lineno - 1] + node.end_col_offset
    return data[:start] + b"pass" + data[end:]


def run_tests(command, copy, environment):
    """-> "passed", "failed" or "timed out"."""
    try:
        done = subprocess.run(command, cwd=copy, env=environment, capture_output=True, text=True,
                              timeout=SECONDS)
    except subprocess.TimeoutExpired:
        return "timed out"
    return "passed" if done.returncode == 0 else "failed"


def main():
    survived = 0
    with tempfile.TemporaryDirectory() as tmp:
        blocker = Path(tmp) / "no-network"
        blocker.mkdir()
        (blocker / "sitecustomize.py").write_text(NO_NETWORK, encoding="utf-8")
        environment = dict(os.environ, PYTHONPATH=str(blocker))
        prefix = SANDBOX if shutil.which("sandbox-exec") else []
        print("network blocked in Python (sitecustomize)"
              + (" and by macOS sandbox-exec" if prefix else "; sandbox-exec not found"))
        copy = Path(tmp) / "js5"
        shutil.copytree(ROOT, copy, ignore=shutil.ignore_patterns("runs", "replay", "__pycache__"))
        for module, tests in MODULES.items():
            command = [*prefix, sys.executable, "-B", "-m", "unittest", tests]
            if run_tests(command, copy, environment) != "passed":
                print(f"{module}: its tests do not pass unchanged under the blocks; sweep stopped")
                return 2
            source = (ROOT / module).read_text(encoding="utf-8")
            data = source.encode("utf-8")
            line_starts = [0]
            for line in data.splitlines(keepends=True):
                line_starts.append(line_starts[-1] + len(line))
            found = statements(source)
            outcomes = []
            for node in found:
                mutated = without(data, line_starts, node)
                ast.parse(mutated)  # a statement replaced by `pass` must still parse
                (copy / module).write_bytes(mutated)
                outcomes.append((node.lineno, run_tests(command, copy, environment)))
            (copy / module).write_bytes(data)
            missed = [lineno for lineno, outcome in outcomes if outcome == "passed"]
            hung = [lineno for lineno, outcome in outcomes if outcome == "timed out"]
            survived += len(missed)
            print(f"{module}: {len(found)} statements, each replaced by pass in turn: "
                  f"{len(found) - len(missed)} caught ({len(hung)} by the {SECONDS}-second limit), "
                  f"{len(missed)} SURVIVED")
            lines = source.splitlines()
            for lineno in hung:
                print(f"  timed out line {lineno}: {lines[lineno - 1].strip()}")
            for lineno in missed:
                print(f"  SURVIVED line {lineno}: {lines[lineno - 1].strip()}")
    return 1 if survived else 0


if __name__ == "__main__":
    sys.exit(main())
