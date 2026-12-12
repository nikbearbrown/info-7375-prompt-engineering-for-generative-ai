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

Left out: docstrings, and a function's closing `return None` (Python returns None anyway, so
`pass` there changes nothing). One statement is kept on purpose although no test can notice
it; KEPT names it and why, and if it survives it is printed as kept, not hidden.

Usage, from the JS5 folder:  python3 -B evidence/test-runs/sweep_statements.py [module ...]
(with modules named, only those are swept; their tests are the ones MODULES lists)"""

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
    "jobwatch/lookup.py": "tests.test_lookup tests.test_lookup_batch",
    "jobwatch/postingfacts.py": "tests.test_postingfacts",
    "checks/validate_packet.py": "tests.test_validate_packet",
    "checks/packet_links.py": "tests.test_packet_links",
    "checks/claim_graph.py": "tests.test_claim_graph",
    "jobwatch/gate.py": "tests.test_gate tests.test_gate_student",
    "checks/select_eval_candidates.py": "tests.test_select_eval_candidates",
    "jobwatch/postingchecks.py": "tests.test_postingchecks",
    "jobwatch/evalscore.py": "tests.test_evalscore",
    "jobwatch/propose.py": "tests.test_propose",
    "jobwatch/decide.py": "tests.test_decide",
    "checks/lookup_check.py": "tests.test_lookup_check",
    "jobwatch/recheck.py": "tests.test_recheck",
}

KEPT = {
    ("jobwatch/lookup.py", 'policy.check_request("GET", item["url"])'):
        "a second guard: every address has already passed _checked_urls, and this Policy is built "
        "from those same addresses, so no test can reach it",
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


def _returns_none(node):
    return isinstance(node, ast.Return) and (
        node.value is None or (isinstance(node.value, ast.Constant) and node.value.value is None))


def statements(source):
    """The simple statements of a module in source order, without docstrings or a function's
    closing `return None`."""
    tree = ast.parse(source)
    closing = {id(node.body[-1]) for node in ast.walk(tree)
               if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and _returns_none(node.body[-1])}
    found = [node for node in ast.walk(tree)
             if isinstance(node, SIMPLE) and id(node) not in closing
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


def main(names=()):
    unknown = set(names) - set(MODULES)
    if unknown:
        print(f"not in MODULES: {sorted(unknown)}")
        return 2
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
            if names and module not in names:
                continue
            command = [*prefix, sys.executable, "-B", "-m", "unittest", *tests.split()]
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
                outcome = run_tests(command, copy, environment)
                if outcome == "passed" and (module, ast.get_source_segment(source, node)) in KEPT:
                    outcome = "kept"
                outcomes.append((node.lineno, ast.get_source_segment(source, node), outcome))
            (copy / module).write_bytes(data)
            missed = [(lineno, text) for lineno, text, outcome in outcomes if outcome == "passed"]
            hung = [(lineno, text) for lineno, text, outcome in outcomes if outcome == "timed out"]
            kept = [(lineno, text) for lineno, text, outcome in outcomes if outcome == "kept"]
            survived += len(missed)
            print(f"{module}: {len(found)} statements, each replaced by pass in turn: "
                  f"{len(found) - len(missed) - len(kept)} caught ({len(hung)} by the {SECONDS}-second limit), "
                  f"{len(kept)} kept on purpose, {len(missed)} SURVIVED")
            for lineno, text in hung:
                print(f"  timed out line {lineno}: {text}")
            for lineno, text in kept:
                print(f"  kept on purpose line {lineno}: {text} ({KEPT[(module, text)]})")
            for lineno, text in missed:
                print(f"  SURVIVED line {lineno}: {text}")
    return 1 if survived else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
