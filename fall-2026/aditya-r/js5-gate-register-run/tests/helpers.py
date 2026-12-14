"""Shared fixtures. Every decision built here is SYNTHETIC (reviewer_kind "synthetic"), never Aditya's."""
import copy
import json
import shutil
import tempfile
from functools import lru_cache
from pathlib import Path

from js5 import checker
from js5.canon import dump, fingerprint
from js5.inputs import ROOT, allow_list, load_all, read_json
from js5.proposal import build
from js5.screen import screen_all

SYNTHETIC_REGISTRY = {
    "reviewers": {
        "synthetic-reviewer-1": {"name": "SYNTHETIC test reviewer", "kind": "synthetic",
                                 "may": ["approve", "refuse", "defer", "escalate", "revoke"]},
        "synthetic-observer": {"name": "SYNTHETIC observer (may only defer)", "kind": "synthetic", "may": ["defer"]},
    },
    "never_reviewers": ["claude-code", "js5-agent", "priya-nair"],
}
PRODUCTION_REGISTRY = read_json(ROOT, "config/reviewers.json")
ALLOW = allow_list(ROOT)
BEFORE_EXPIRY = "2026-12-10T15:00:00Z"


@lru_cache(maxsize=None)
def _data(planted_board=False):
    extra = [("planted", "js5-planted", "eval/planted/planted_board.json", "greenhouse")] if planted_board else []
    return load_all(ROOT, extra_boards=extra)


@lru_cache(maxsize=None)
def _results(plant=None):
    data = _data()
    reader = None
    if plant:
        from js5.planted import naive_workplace
        reader = naive_workplace
    return screen_all(data, workplace_reader=reader, keys_expected=data["carried_forward"])


def results(plant=None):
    return copy.deepcopy(_results(plant))


def proposal(plant=None, batch=1, res=None):
    prior = read_json(ROOT, "config/prior_labels.json")["labels"]
    p, blob = build(_data(), res if res is not None else results(plant), prior, batch=batch, plant=plant)
    return p, blob


def checked(p, blob):
    """Run the independent checker on p, written to a temporary folder (the repo is not touched)."""
    d = Path(tempfile.mkdtemp(prefix="js5-test-"))
    (d / "proposal.json").write_text(dump(p), encoding="utf-8")
    (d / "fingerprint.txt").write_text(fingerprint(p) + "\n")
    (d / p["filter_rejected"]["keys_file"]).write_bytes(blob)
    rep = checker.check(d / "proposal.json", ROOT)
    shutil.rmtree(d)
    return rep


def decision(p, outcome="approve", reviewer="synthetic-reviewer-1", kind="synthetic", decided=BEFORE_EXPIRY, **extra):
    d = {"schema": "js5-decision/1", "decision_id": "D-SYNTH-01", "proposal_fingerprint": fingerprint(p),
         "outcome": outcome, "reviewer": reviewer, "reviewer_kind": kind, "decided_utc": decided,
         "covers": list(p["decision_covers"]), "reason": "SYNTHETIC test decision", "recorded_by": "tests (synthetic)"}
    d.update(extra)
    return d


def temp_root():
    """A copy of the inputs a run needs, so a run in a test never writes into the repo."""
    d = Path(tempfile.mkdtemp(prefix="js5-root-"))
    for sub in ("config", "raw", "eval/planted", "persona", "resume", "filters"):
        shutil.copytree(ROOT / sub, d / sub, dirs_exist_ok=True)
    shutil.copy(ROOT / "eval/EVAL_SET.json", d / "eval/EVAL_SET.json")
    shutil.copy(ROOT / "MANIFEST.sha256", d / "MANIFEST.sha256")
    return d


def load(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))
