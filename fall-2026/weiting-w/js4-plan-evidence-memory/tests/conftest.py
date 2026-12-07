from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import js3path  # noqa: F401,E402


@pytest.fixture(scope="session")
def plan() -> dict:
    return json.loads((ROOT / "plan" / "plan.json").read_text())


@pytest.fixture(scope="session")
def run_log() -> dict:
    p = ROOT / "evidence" / "run-log.json"
    if not p.exists():
        pytest.skip("no run log; run `python3 -m plan.runner` first")
    return json.loads(p.read_text())


@pytest.fixture(scope="session")
def matrix() -> dict:
    p = ROOT / "evidence" / "evidence-matrix.json"
    if not p.exists():
        pytest.skip("no evidence matrix; run the plan first")
    return json.loads(p.read_text())


@pytest.fixture(scope="session")
def diff() -> dict:
    p = ROOT / "evidence" / "memory-diff.json"
    if not p.exists():
        pytest.skip("no memory diff; run the plan first")
    return json.loads(p.read_text())


def json_tail(rel: str) -> dict:
    return json.loads((ROOT / rel).read_text().split("\n--- json ---\n")[1])
