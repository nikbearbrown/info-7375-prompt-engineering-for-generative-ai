"""The held-out / no-answer lock in scripts/eval_mini.py (contract section 14).

Both splits were run once. eval_mini.py must refuse them unless given --confirm-rerun with
a non-empty --reason, and a rerun must be appended to the run log with that reason.

Safety: every test swaps in fakes for loading data, git and the log paths (all in tmp_path),
so a broken lock can never run a real held-out query or touch the committed run log.
"""

from __future__ import annotations

import importlib.util
from pathlib import Path
from types import ModuleType

import pytest

from arl.config import PROJECT_ROOT

SCRIPT = PROJECT_ROOT / "scripts" / "eval_mini.py"


class WouldRun(Exception):
    """Raised by the fake data loader: reaching it means the lock let the run through."""


@pytest.fixture()
def em(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> ModuleType:
    spec = importlib.util.spec_from_file_location("eval_mini_under_test", SCRIPT)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)

    def fake_load_mini(*_a, **_k):
        raise WouldRun("data loading reached")

    clean = {"commit": "0" * 40, "dirty": False, "code_dirty": False, "uncommitted_paths": []}
    monkeypatch.setattr(module, "load_mini", fake_load_mini)
    monkeypatch.setattr(module, "git_state", lambda: dict(clean))
    monkeypatch.setattr(module, "DEFAULT_OUT", tmp_path / "eval")
    monkeypatch.setattr(module, "RUN_LOG", tmp_path / "eval" / "heldout_run_log.md")
    monkeypatch.setattr(module, "PROJECT_ROOT", tmp_path)
    (tmp_path / "eval").mkdir()
    return module


@pytest.mark.parametrize("split", ["heldout", "noanswer"])
@pytest.mark.parametrize(
    "extra",
    [
        [],
        ["--confirm-rerun"],
        ["--reason", "fix a bug"],
        ["--confirm-rerun", "--reason", "   "],
    ],
)
def test_locked_split_is_refused_without_confirm_and_reason(em, split, extra) -> None:
    with pytest.raises(SystemExit, match="locked"):
        em.main(["--split", split, *extra])
    assert not em.RUN_LOG.exists(), "a refused run must not be logged as started"


@pytest.mark.parametrize("split", ["heldout", "noanswer"])
def test_confirmed_rerun_is_logged_with_reason_before_it_runs(em, split) -> None:
    with pytest.raises(WouldRun):
        em.main(["--split", split, "--confirm-rerun", "--reason", "evaluator bug fixed"])
    log = em.RUN_LOG.read_text()
    assert f"## {split}: RERUN started" in log
    assert "- reason: evaluator bug fixed" in log
    assert "evaluator commit: " + "0" * 40 in log
    assert "outcome: FAILED" in log  # the fake loader stopped it, and that is logged too
    reruns = list((em.DEFAULT_OUT / "reruns").iterdir())
    assert len(reruns) == 1 and reruns[0].name.endswith(f"_{split}")
    assert (reruns[0] / f"{split}_FAILED_traceback.txt").exists()


def test_rerun_never_writes_to_the_original_result_names(em) -> None:
    with pytest.raises(WouldRun):
        em.main(["--split", "heldout", "--confirm-rerun", "--reason", "x"])
    assert not (em.DEFAULT_OUT / "heldout_summary.json").exists()


def test_dev_is_not_locked_but_rejects_rerun_flags(em) -> None:
    with pytest.raises(SystemExit, match="only to heldout"):
        em.main(["--split", "dev", "--confirm-rerun", "--reason", "x"])
    with pytest.raises(WouldRun):  # dev goes straight on to load data
        em.main(["--split", "dev", "--limit", "1", "--out-dir", str(em.DEFAULT_OUT / "d")])


def test_committed_run_log_records_one_run_of_each_split() -> None:
    log = (PROJECT_ROOT / "evidence" / "scout" / "eval" / "heldout_run_log.md").read_text()
    assert log.count("## heldout: started") == 1
    assert log.count("## noanswer: started") == 1
    assert log.count("outcome: OK") == 2
