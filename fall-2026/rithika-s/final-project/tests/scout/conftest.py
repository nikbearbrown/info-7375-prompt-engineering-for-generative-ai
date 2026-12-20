"""Shared fixtures for the ARL Scout tests (docs/scout/CONTRACT.md).

This file must not import `arl.scout`: the tests are written before the package exists,
and a failing import here would abort the whole session instead of showing which test
files fail. Scripted test policies live in scout_policies.py (which does import it).

The retrievers in scout_helpers.make_tools are deterministic test doubles over the
synthetic fixture corpus, so these tests never load a model or touch the network:
  bm25_search   = number of shared content tokens (ties broken by pid)
  dense_search  = Jaccard overlap of content tokens (ties broken by pid)
  hybrid_search = RRF (k=60) of the two, via arl.fusion.rrf
"""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest
from scout_helpers import FIXTURE_DIR, make_tools, read_jsonl


@pytest.fixture(scope="session")
def passages() -> dict[str, str]:
    """{pid: text} for the synthetic fixture corpus."""
    return {r["pid"]: r["text"] for r in read_jsonl(FIXTURE_DIR / "passages.jsonl")}


@pytest.fixture(scope="session")
def questions() -> dict[str, dict[str, Any]]:
    """{qid: question row} for the fixture questions."""
    return {r["qid"]: r for r in read_jsonl(FIXTURE_DIR / "questions.jsonl")}


@pytest.fixture(scope="session")
def by_case(questions: dict[str, dict[str, Any]]) -> dict[str, dict[str, Any]]:
    """The first question of each `case` (answerable, F1_no_answer, F2_injection, ...)."""
    out: dict[str, dict[str, Any]] = {}
    for row in questions.values():
        out.setdefault(row["case"], row)
    return out


@pytest.fixture()
def tools(passages: dict[str, str]) -> dict[str, Callable[..., Any]]:
    """Fresh offline read tools for one test."""
    return make_tools(passages)


@pytest.fixture()
def runs_root(tmp_path: Path) -> Path:
    """A fresh runs/ directory inside pytest's temporary folder."""
    root = tmp_path / "runs"
    root.mkdir()
    return root
