# Written by Claude Code (Opus 5.5) on 2026-12-17 for the milestone-1 tests (packet/PLAN.md section 8),
# before the milestone-1 implementation. The AST import helper follows JS4 tests/test_static.py (commit 07bf7f9a).
"""Shared helpers for the milestone-1 tests: fixture paths, a loop config, hashing, network blocking."""

import ast
import contextlib
import hashlib
import importlib
import json
import pathlib
import socket
import subprocess
from unittest import mock

PROJECT_ROOT = pathlib.Path(__file__).resolve().parent.parent
AGENT_DIR = PROJECT_ROOT / "agent"
FIXTURES = PROJECT_ROOT / "fixtures" / "synthetic"
SLIM = FIXTURES / "slim_synthetic.csv"
INPUTS = FIXTURES / "inputs.csv"
RESPONSES = FIXTURES / "responses"
SEEDED_EXPECTATIONS = FIXTURES / "seeded_expectations.json"
MANIFEST = json.loads((FIXTURES / "manifest.json").read_text(encoding="utf-8"))
FIXTURE_PROVENANCE = "FIXTURE — not Claude output"
KEEP_LIST = ("CASE_NUMBER", "CASE_STATUS", "RECEIVED_DATE", "DECISION_DATE", "VISA_CLASS", "JOB_TITLE",
             "SOC_CODE", "SOC_TITLE", "FULL_TIME_POSITION", "EMPLOYER_NAME", "TRADE_NAME_DBA",
             "EMPLOYER_CITY", "EMPLOYER_STATE", "NAICS_CODE", "WORKSITE_CITY", "WORKSITE_STATE")
INPUT_IDS = tuple(f"{n:03d}" for n in range(1, 13))


def load(module):
    """Import agent.<module>; return (module, None) or (None, the ImportError) so tests fail, not crash."""
    try:
        return importlib.import_module(f"agent.{module}"), None
    except ImportError as error:
        return None, error


def sha256_file(path):
    return hashlib.sha256(pathlib.Path(path).read_bytes()).hexdigest()


def loop_config(runs_root, run_id="SEEDED-RUN-1", inputs=INPUTS, inputs_sha256=None, **overrides):
    """A replay-mode loop config over the SEEDED fixtures (see tests/test_loop.py for the keys)."""
    config = {
        "run_id": run_id,
        "runs_root": str(runs_root),
        "mode": "replay",
        "inputs_path": str(inputs),
        "inputs_sha256": inputs_sha256 or sha256_file(inputs),
        "slim_path": str(SLIM),
        "slim_sha256": MANIFEST["slim_sha256"],
        "responses_dir": str(RESPONSES),
        "responses_manifest_sha256": MANIFEST["responses_manifest_sha256"],
        "seeded_expectations_path": str(SEEDED_EXPECTATIONS),
        "seeded_expectations_sha256": MANIFEST["seeded_expectations_sha256"],
    }
    config.update(overrides)
    return config


def write_inputs_prefix(path, count):
    """Write the header and the first `count` rows of the fixture inputs (input IDs stay the same)."""
    lines = INPUTS.read_text(encoding="utf-8").splitlines(keepends=True)
    pathlib.Path(path).write_text("".join(lines[:count + 1]), encoding="utf-8")
    return path


def _refuse(*args, **kwargs):
    raise AssertionError("network or subprocess use attempted in an offline test")


@contextlib.contextmanager
def no_network_or_subprocess():
    """Every socket connection and every subprocess call fails the test."""
    with contextlib.ExitStack() as stack:
        for target, name in ((socket.socket, "connect"), (socket.socket, "connect_ex"),
                             (socket, "create_connection"), (socket, "getaddrinfo"),
                             (subprocess, "run"), (subprocess, "Popen"), (subprocess, "call"),
                             (subprocess, "check_output")):
            stack.enter_context(mock.patch.object(target, name, _refuse))
        yield


def imported_modules(path):
    """Yield (module, level) for every import in a source file, including __import__ and import_module calls."""
    tree = ast.parse(pathlib.Path(path).read_text(encoding="utf-8"))
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                yield alias.name, 0
        elif isinstance(node, ast.ImportFrom):
            module = node.module or ""
            yield module, node.level
            for alias in node.names:  # from agent import retrieve
                yield f"{module}.{alias.name}" if module else alias.name, node.level
        elif isinstance(node, ast.Call):
            name = getattr(node.func, "id", None) or getattr(node.func, "attr", None)
            if name in ("__import__", "import_module"):
                for arg in node.args[:1]:
                    if isinstance(arg, ast.Constant) and isinstance(arg.value, str):
                        yield arg.value, 0


def names_used(path):
    """Every identifier and attribute name in a source file."""
    tree = ast.parse(pathlib.Path(path).read_text(encoding="utf-8"))
    for node in ast.walk(tree):
        if isinstance(node, ast.Name):
            yield node.id
        elif isinstance(node, ast.Attribute):
            yield node.attr
