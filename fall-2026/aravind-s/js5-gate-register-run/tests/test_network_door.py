"""CONTRACT.md Refuses 1 and 4: fetch.py is the only module that can reach the network.

Reads every module's imports (without running them) and fails if any other module imports a
networking or messaging library, or if anything but the Claude judge can start a program. Since JS4,
search.py may start one program too, and only that one: PLAN.md's independent checker,
`python3 -I tools/check_claims.py`, with a time limit.
"""

import ast
import unittest
from pathlib import Path

PACKAGE = Path(__file__).resolve().parent.parent / "job_agent"
NETWORK = {"urllib.request", "urllib.error", "http", "http.client", "http.server", "socket", "ssl", "smtplib",
           "ftplib", "imaplib", "poplib", "telnetlib", "xmlrpc", "webbrowser", "asyncio", "requests", "httpx",
           "urllib3", "aiohttp"}
ALLOWED = {"fetch.py": {"urllib.request", "urllib.error", "http.client"}}  # http.client: to name a dropped answer
STARTS_PROGRAMS = {"subprocess", "os.system", "pty"}
MAY_START_PROGRAMS = {"claude_judge.py"}
STARTS_ONLY_THE_CHECKER = "search.py"  # PLAN.md, Permissions: "One process"


def imports(path: Path) -> set:
    names = set()
    for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
        if isinstance(node, ast.Import):
            names.update(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module and node.level == 0:
            names.add(node.module)
    return names


def matches(name: str, banned: set) -> bool:
    return any(name == b or name.startswith(b + ".") for b in banned)


class NetworkDoorTest(unittest.TestCase):
    def test_only_fetch_imports_networking(self):
        for path in sorted(PACKAGE.glob("*.py")):
            used = {n for n in imports(path) if matches(n, NETWORK)}
            with self.subTest(module=path.name):
                self.assertLessEqual(used, ALLOWED.get(path.name, set()))

    def test_only_the_claude_judge_may_start_a_program(self):
        for path in sorted(PACKAGE.glob("*.py")):
            if path.name in MAY_START_PROGRAMS or path.name == STARTS_ONLY_THE_CHECKER:
                continue
            used = {n for n in imports(path) if matches(n, STARTS_PROGRAMS)}
            source = path.read_text(encoding="utf-8")
            with self.subTest(module=path.name):
                self.assertEqual(used, set())
                self.assertNotIn("os.system(", source)
                self.assertNotIn("os.popen(", source)


    def test_the_search_run_starts_only_the_checker_isolated_and_with_a_time_limit(self):
        source = (PACKAGE / STARTS_ONLY_THE_CHECKER).read_text(encoding="utf-8")
        tree = ast.parse(source)
        calls = [n for n in ast.walk(tree) if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute)
                 and isinstance(n.func.value, ast.Name) and n.func.value.id == "subprocess"]
        self.assertEqual([c.func.attr for c in calls], ["run"])  # one call, and nothing but subprocess.run
        self.assertIn("timeout", {k.arg for k in calls[0].keywords})
        self.assertIn('[sys.executable, "-I", str(CHECKER)]', source)
        self.assertIn('CHECKER = REPO / "tools" / "check_claims.py"', source)
        self.assertNotIn("shell=True", source)
        self.assertNotIn("os.system(", source)
        self.assertNotIn("os.popen(", source)


if __name__ == "__main__":
    unittest.main()
