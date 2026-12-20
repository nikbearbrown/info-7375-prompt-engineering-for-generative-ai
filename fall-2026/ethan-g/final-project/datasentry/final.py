"""Scoring after approval (CONTRACT.md sections 15 and 16): each version's after-approval sets, once, with the
approved checks unchanged. Version 1: February 2025 and green October 2026 (data/heldout/, heldout/MANIFEST.json).
Version 2: yellow June 2026 and green October 2026 rebuilt (data/heldout-v2/, heldout/MANIFEST-v2.json). An approval
scores only its own version's sets.

    .venv/bin/python -m datasentry.final approved/<run>/approval.json yellow-2025-02
    .venv/bin/python -m datasentry.final approved/<run>/approval.json yellow-2025-02 --diagnose   # afterwards: which rule, which row

It refuses, and scores nothing, unless:
  - the record is an approval (not a refusal or deferral) that the gate made: it is in approved/gate-log.jsonl, its run
    met the pass line, and the view it says was shown is there unchanged (a record written by hand with the right
    hashes would pass gate.verify, so verify alone is not enough);
  - gate.verify finds nothing changed since the approval;
  - the set is one scored only after approval (yellow October is scored by the run, before the gate);
  - the checks were approved for this table (the set has the same columns);
  - the set belongs to the approved run's version, and its files are exactly the ones frozen in that version's
    manifest;
  - the set has not been scored before, with these or any other approved checks: it is scored once.
The result goes next to the approval, in approved/<run>/heldout-<set>.json, and is reported whatever it shows.
This is the only caller allowed to unlock those sets in the scorer (tests/test_must_never.py checks that).
"""
import argparse
import datetime as dt
import hashlib
import json
import sys
from pathlib import Path

import pandas as pd

from datasentry import gate, run
from datasentry.score import AFTER_APPROVAL, score

HELDOUT_ROOT = gate.ROOT / "data" / "heldout"


class Refused(Exception):
    pass


def _sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def frozen_manifests():
    """{set name: {file: sha256}} from every version's manifest, for the sets scored after approval (raw/ left out)."""
    out = {}
    for v in run.VERSIONS.values():
        if v["manifest"].exists():
            out.update({s["name"]: {k: h for k, h in s["sha256"].items() if not k.startswith("raw/")}
                        for s in json.loads(v["manifest"].read_text())["sets"] if s["name"] in AFTER_APPROVAL})
    return out


def _root(set_name, heldout_root):
    return Path(heldout_root) if heldout_root else run.VERSIONS[run.set_version(set_name) or 1]["heldout_root"]


def approved_version(rec):
    run_dir = Path(rec["run_dir"]) if Path(rec["run_dir"]).is_absolute() else gate.ROOT / rec["run_dir"]
    return run.version_of(json.loads((run_dir / "state.json").read_text()))


def approval_counts(rec, approved_dir=gate.APPROVED, dev_clean=None, heldout_dir=None, manifest=None,
                    contract=gate.CONTRACT):
    """Raises Refused unless rec is an approval the gate made (in its log, for a run that met the pass line, with
    the view that was shown) and nothing it is bound to has changed since (gate.verify)."""
    if rec.get("decision") != "approve":
        raise Refused(f"refused: this record is not an approval (it is a {rec.get('decision')!r}); nothing was scored")
    # gate.verify says nothing changed since the approval; these say the gate made it
    log = Path(approved_dir) / "gate-log.jsonl"
    if not log.exists() or rec not in [json.loads(l) for l in log.read_text().splitlines() if l.strip()]:
        raise Refused("refused: this approval is not in the gate's log (approved/gate-log.jsonl), so the gate did not "
                      "make it; nothing was scored")
    run_dir = Path(rec["run_dir"]) if Path(rec["run_dir"]).is_absolute() else gate.ROOT / rec["run_dir"]
    stopped = json.loads((run_dir / "state.json").read_text()).get("stop_reason")
    if stopped != "pass line met":
        raise Refused(f"refused: the run did not meet the pass line (it stopped with '{stopped}'), so there was "
                      f"nothing to approve; nothing was scored")
    view = Path(rec.get("view_file") or "")
    view = view if view.is_absolute() else gate.ROOT / view
    if not view.is_file() or _sha(view) != rec.get("view_sha256"):
        raise Refused("refused: the view this approval says was shown is missing or different; nothing was scored")
    changed = gate.verify(rec, dev_clean=dev_clean, heldout_dir=heldout_dir, contract=contract,
                          approved_dir=approved_dir, manifest=manifest)
    if changed:
        raise Refused("refused: the approval no longer counts, so nothing was scored:\n- " + "\n- ".join(changed))
    return rec


def score_after_approval(approval_file, set_name, heldout_root=None, manifests=None, out=print,
                         dev_clean=None, heldout_dir=None, manifest=None, contract=gate.CONTRACT,
                         approved_dir=gate.APPROVED):
    if set_name not in AFTER_APPROVAL:
        raise Refused(f"refused: {set_name} is not scored here; only {', '.join(AFTER_APPROVAL)} are scored after "
                      f"approval (yellow October is scored by the run, before the gate)")
    rec = approval_counts(json.loads(Path(approval_file).read_text()), approved_dir, dev_clean, heldout_dir,
                          manifest, contract)
    have_v, want_v = approved_version(rec), run.set_version(set_name)
    if have_v != want_v:
        raise Refused(f"refused: these checks were approved in a version {have_v} run; {set_name} is a version "
                      f"{want_v} set, and an approval scores only its own version's after-approval sets "
                      f"({', '.join(run.VERSIONS[have_v]['after_approval'])}); nothing was scored")
    h = _root(set_name, heldout_root) / set_name
    cols = list(pd.read_parquet(h / "clean.parquet").columns)
    if cols != rec["table_columns"]:
        raise Refused(f"refused: these checks were approved for another table ({', '.join(rec['table_columns'])}), "
                      f"not {set_name} ({', '.join(cols)})")
    want = (manifests if manifests is not None else frozen_manifests())[set_name]
    have = {str(f.relative_to(h)): _sha(f) for f in sorted(h.rglob("*"))
            if f.is_file() and (f.name == "clean.parquet" or f.parent.name == "planted")}
    bad = sorted(k for k in set(want) | set(have) if want.get(k) != have.get(k))
    if bad:
        raise Refused(f"refused: {set_name} differs from "
                      f"{run.VERSIONS[want_v]['manifest'].relative_to(gate.ROOT)}: {', '.join(bad)}")
    d = Path(approved_dir) / rec["run_id"]
    result_file = d / f"heldout-{set_name}.json"
    done = sorted(Path(approved_dir).glob(f"*/heldout-{set_name}.json"))     # once overall, across every approval
    if done:
        raise Refused(f"refused: {set_name} was already scored once, with the checks approved for "
                      f"{done[0].parent.name}; it is scored once, whichever checks are approved later")

    res = score(d / "checks.py", h / "clean.parquet", h / "planted", after_approval=True)
    res.update(scored=dt.datetime.now().astimezone().isoformat(timespec="seconds"),
               set={"name": set_name, "sha256": have},
               approval={"run_id": rec["run_id"], "time": rec["time"], "view_sha256": rec["view_sha256"],
                         "checks_sha256": rec["bound_to"]["checks_sha256"]})
    result_file.write_text(json.dumps(res, indent=1, default=str) + "\n")
    out(f"{set_name}: {res['caught']}/{res['total']} caught, clean copy {'passes' if res['clean']['pass'] else 'FAILS'}"
        f" ({res['clean']['flagged_rows']} good rows flagged); recorded in {result_file}")
    return res


def _plain(v):
    return v.isoformat() if hasattr(v, "isoformat") else (v.item() if hasattr(v, "item") else v)


def diagnose(approval_file, set_name, heldout_root=None, out=print, approved_dir=gate.APPROVED):
    """Which rule flagged which good row of a held-out clean copy, after the set was scored once with these approved
    checks. Not a new score: the recorded result is left as it is, and this goes in its own file."""
    from pandera.errors import SchemaErrors
    sys.path.insert(0, str(gate.ROOT))
    from loop import check_policy
    from score_checks import load_schema
    rec = json.loads(Path(approval_file).read_text())
    d = Path(approved_dir) / rec["run_id"]
    result_file = d / f"heldout-{set_name}.json"
    if not result_file.exists():
        raise Refused(f"refused: {set_name} has not been scored with these checks; a diagnosis only follows the score")
    scored = json.loads(result_file.read_text())
    checks = d / "checks.py"
    if _sha(checks) != scored["checks_sha256"] or check_policy(checks.read_text()):
        raise Refused("refused: the approved checks are not the ones that were scored")
    h = _root(set_name, heldout_root) / set_name
    have = {str(f.relative_to(h)): _sha(f) for f in sorted(h.rglob("*"))
            if f.is_file() and (f.name == "clean.parquet" or f.parent.name == "planted")}
    if have != scored["set"]["sha256"]:
        raise Refused(f"refused: {set_name} has changed since it was scored")
    df = pd.read_parquet(h / "clean.parquet")
    try:
        load_schema(checks).validate(df, lazy=True)
        rows = None
    except SchemaErrors as e:
        rows = e.failure_cases[e.failure_cases["index"].notna()]
    flagged = []
    for idx, g in ([] if rows is None else rows.groupby("index")):
        i = int(idx)
        flagged.append({"row": i, "rules": [{"column": str(r["column"]) if r["schema_context"] == "Column" else "the whole table",
                                             "check": str(r["check"]), "value": str(r["failure_case"])}
                                            for _, r in g.iterrows()],
                        "values": {c: _plain(v) for c, v in df.loc[i].items()}})
    res = {"what": "a diagnosis made after the score, not a new score: which rule flagged which good row of the "
                   "held-out clean copy", "set": set_name, "scored_result": gate._rel(result_file),
           "checks_sha256": scored["checks_sha256"], "flagged_rows": len(flagged), "flagged": flagged,
           "diagnosed": dt.datetime.now().astimezone().isoformat(timespec="seconds")}
    (d / f"diagnosis-{set_name}.json").write_text(json.dumps(res, indent=1, default=str) + "\n")
    for f in flagged:
        out(f"row {f['row']}: " + "; ".join(f"{r['column']} {r['check']} (value {r['value']})" for r in f["rules"]))
    return res


def main(argv=None):
    ap = argparse.ArgumentParser(description="Score an after-approval set (February 2025 or green October 2026 in "
                                             "version 1; June 2026 or green October 2026 in version 2), once.")
    ap.add_argument("approval", help="approved/<run>/approval.json")
    ap.add_argument("set", choices=AFTER_APPROVAL)
    ap.add_argument("--diagnose", action="store_true", help="after scoring: which rule flagged which good row")
    a = ap.parse_args(argv)
    try:
        if a.diagnose:
            diagnose(a.approval, a.set)
            return 0
        rec = json.loads(Path(a.approval).read_text())
        score_after_approval(a.approval, a.set, manifest=gate.live_manifest(approved_version(rec)))
        return 0
    except Refused as e:
        print(e)
        return 1


if __name__ == "__main__":
    sys.exit(main())
