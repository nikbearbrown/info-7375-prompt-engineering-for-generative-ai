"""verify.py approval check: PENDING until cleared, FAIL when the approved fingerprint is wrong."""

import importlib
import json
import shutil
import sys
from pathlib import Path

# Import the JS5 folder directly, so the tests also collect when conftest.py is not loaded.
_JS5_DIR = str(Path(__file__).resolve().parents[1])
if _JS5_DIR not in sys.path:
    sys.path.insert(0, _JS5_DIR)
_verify_checks = importlib.import_module("verify_checks")
JS5, check_approval = _verify_checks.JS5, _verify_checks.check_approval

HERE = Path(__file__).resolve().parents[1]
APPROVAL = """# APPROVAL

## Cleared by

{cleared}

## Approved fingerprint

{fp}
"""


def make_root(tmp_path, cleared, fp):
    js5 = tmp_path / JS5
    shutil.copytree(HERE / "gate", js5 / "gate", ignore=shutil.ignore_patterns("__pycache__"))
    (js5 / "APPROVAL.md").write_text(APPROVAL.format(cleared=cleared, fp=fp), encoding="utf-8")
    (tmp_path / "shortlist").mkdir()
    posting = {"board": "acme", "posting_id": 1, "url": "u", "title": "Software Engineer", "location": "NY"}
    (tmp_path / "shortlist" / "shortlist.json").write_text(json.dumps({"postings": [posting]}), encoding="utf-8")
    return tmp_path


def test_pending_when_not_cleared(tmp_path):
    assert check_approval(make_root(tmp_path, "PENDING", "PENDING"))[0] == "PENDING"


def test_fail_when_fingerprint_mismatch(tmp_path):
    assert check_approval(make_root(tmp_path, "Reviewer", "f" * 64))[0] == "FAIL"
