"""The scorer, for any plan: it reads the checks, the clean copy, the planted copies and the answer key, and nothing
else. It never reads the plan or the spec, so the planner cannot influence the marking (CONTRACT.md section 4).

The marking is the same as score_checks.py, which marked the November runs (it reuses its load_schema and run):
  clean copy        any flagged row, column-level failure or crashing check means it does not pass
  each planting     CAUGHT (every planted row flagged) · PARTLY CAUGHT · MISSED · ERROR
                    duplicate_rows: a pair counts if the copy or its original is flagged
                    wrong_type: caught by a real (non-crashing) column-level failure on that column

Two refusals (CONTRACT.md section 15):
  - checks that break the code policy (section 12) are never run, however they got there; every planting is an ERROR;
  - the after-approval sets (version 1: February 2025 and green October 2026; version 2: yellow June 2026 and green
    October 2026, rebuilt) are scored only after approval: the scorer refuses them unless the caller has checked the
    approval first. It knows a planted folder by its folder name and by its answer key's sha256, and (version 2) a
    clean copy by its sha256, in heldout/MANIFEST.json and heldout/MANIFEST-v2.json, so a copy elsewhere, or an
    after-approval clean copy paired with some other planted folder, is refused too.
"""
import hashlib
import json
from pathlib import Path

import pandas as pd

from datasentry.exam import load_key
from loop import check_policy
from score_checks import load_schema, run

ROOT = Path(__file__).resolve().parent.parent
AFTER_APPROVAL = ("yellow-2025-02", "green-2026-10", "yellow-2026-06-v2", "green-2026-10-v2")
MANIFESTS = (ROOT / "heldout" / "MANIFEST.json", ROOT / "heldout" / "MANIFEST-v2.json")


class ScoreRefused(Exception):
    pass


def _after_approval_sets(manifests=None):
    for m in (MANIFESTS if manifests is None else manifests):
        if Path(m).exists():
            yield from (s for s in json.loads(Path(m).read_text())["sets"] if s["name"] in AFTER_APPROVAL)


def frozen_answer_keys(manifests=None):
    """{answer key sha256: set name} for the sets scored only after approval."""
    return {s["sha256"]["planted/answer_key.json"]: s["name"] for s in _after_approval_sets(manifests)}


def frozen_clean_copies(manifests=None):
    """{clean copy sha256: set name} for the sets scored only after approval."""
    return {s["sha256"]["clean.parquet"]: s["name"] for s in _after_approval_sets(manifests) if "clean.parquet" in s["sha256"]}


def after_approval_set(planted_dir, keys=None):
    planted_dir = Path(planted_dir).resolve()
    if planted_dir.parent.name in AFTER_APPROVAL:
        return planted_dir.parent.name
    key = planted_dir / "answer_key.json"
    if not key.exists():
        return None
    return (frozen_answer_keys() if keys is None else keys).get(hashlib.sha256(key.read_bytes()).hexdigest())


def _verdict(planted, caught, err):
    if err:
        return "ERROR"
    return "CAUGHT" if caught == planted else ("MISSED" if caught == 0 else "PARTLY CAUGHT")


def score(checks, clean, planted_dir, after_approval=False):
    checks, planted_dir = Path(checks), Path(planted_dir)
    held = after_approval_set(planted_dir) or frozen_clean_copies().get(hashlib.sha256(Path(clean).read_bytes()).hexdigest())
    if held and not after_approval:
        raise ScoreRefused(f"refused: {held} is scored only after approval, through datasentry/final.py")
    key = load_key(planted_dir)
    res = {"checks": checks.name, "checks_sha256": hashlib.sha256(checks.read_bytes()).hexdigest(),
           "planted": planted_dir.name, "seed": key.get("seed"), "plantings": []}
    try:
        broken = check_policy(checks.read_text())
        if broken:
            raise ScoreRefused("the checks break the code policy, so they were not run: " + "; ".join(broken))
        schema = load_schema(checks)
    except Exception as e:
        err = str(e)[:300] if isinstance(e, ScoreRefused) else f"{type(e).__name__}: {str(e)[:160]}"
        res["clean"] = {"flagged_rows": 0, "column_failures": [], "crashed_checks": [], "error": err, "pass": False}
        res["plantings"] = [{"id": p["id"], "op": p["op"], "columns": p["columns"], "planted": None, "caught": 0,
                             "verdict": "ERROR", "error": err} for p in key["plantings"]]
        res.update(caught=0, total=len(key["plantings"]), all_caught=False)
        return res
    rows, cols, crash, err = run(schema, pd.read_parquet(clean))
    res["clean"] = {"flagged_rows": len(rows), "column_failures": cols, "crashed_checks": crash, "error": err,
                    "pass": not (rows or cols or crash or err)}
    for p in key["plantings"]:
        r, c, _, e = run(schema, pd.read_parquet(planted_dir / p["file"]))
        if p["op"] == "wrong_type":
            planted, caught = 1, int(any(col == p["columns"][0] for col, _ in c))
        elif p["op"] == "duplicate_rows":
            pairs = list(zip(p["copies"], p["originals"]))
            planted, caught = len(pairs), sum(1 for a, b in pairs if a in r or b in r)
        else:
            planted, caught = len(p["rows"]), len(set(p["rows"]) & r)
        res["plantings"].append({"id": p["id"], "op": p["op"], "columns": p["columns"], "planted": planted,
                                 "caught": caught, "verdict": _verdict(planted, caught, e), "error": e})
    res["caught"] = sum(1 for p in res["plantings"] if p["verdict"] == "CAUGHT")
    res["total"] = len(res["plantings"])
    res["all_caught"] = res["caught"] == res["total"]
    return res
