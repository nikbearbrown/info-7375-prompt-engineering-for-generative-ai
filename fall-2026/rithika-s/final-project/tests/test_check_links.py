"""Tests for tools/check_links.py: the real manifest passes, and each kind of break fails."""

from __future__ import annotations

import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "docs" / "scout" / "packet" / "links.json"


def load_checker():
    """Import tools/check_links.py as a module (tools/ is not a package)."""
    spec = importlib.util.spec_from_file_location("check_links", ROOT / "tools" / "check_links.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def write_copy(tmp_path: Path, change) -> Path:
    """Write a changed copy of the real manifest and return its path."""
    manifest = json.loads(MANIFEST.read_text("utf-8"))
    change(manifest)
    out = tmp_path / "links.json"
    out.write_text(json.dumps(manifest), "utf-8")
    return out


def test_real_manifest_passes() -> None:
    assert load_checker().main(["check_links.py", str(MANIFEST)]) == 0


def test_wrong_phrase_fails(tmp_path: Path) -> None:
    def change(m):
        m["links"][0]["phrase"] = "a phrase no target contains 7f3a"

    assert load_checker().main(["x", str(write_copy(tmp_path, change))]) == 1


def test_unlisted_link_fails(tmp_path: Path) -> None:
    def change(m):
        m["links"].pop(0)

    assert load_checker().main(["x", str(write_copy(tmp_path, change))]) == 1


def test_unknown_commit_fails(tmp_path: Path) -> None:
    if not (Path(__file__).resolve().parents[1] / ".git").exists():
        import pytest

        pytest.skip("needs git history (found by the stranger run, 2026-12-20)")

    def change(m):
        m["commits"]["abcdef0"] = "no such commit"

    assert load_checker().main(["x", str(write_copy(tmp_path, change))]) == 1


def test_target_outside_repo_fails() -> None:
    ok, why = load_checker().check_target("README.md", "../../etc/hosts", "localhost")
    assert not ok
    assert why == "target resolves outside the repository"
