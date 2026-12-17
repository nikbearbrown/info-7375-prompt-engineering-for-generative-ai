"""Scoring after approval (CONTRACT.md sections 15 and 16): February 2025 and the frozen green set, once, with the
approved checks unchanged.

    .venv/bin/python -m datasentry.final approved/<run>/approval.json yellow-2025-02

It refuses, and scores nothing, unless:
  - the record is an approval (not a refusal or deferral), and gate.verify finds nothing changed since it;
  - the set is one scored only after approval (yellow October is scored by the run, before the gate);
  - the checks were approved for this table (the set has the same columns);
  - the set's files are exactly the ones frozen in heldout/MANIFEST.json;
  - the set has not been scored for this approval before: it is scored once.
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

from datasentry import gate
from datasentry.score import AFTER_APPROVAL, score

HELDOUT_ROOT = gate.ROOT / "data" / "heldout"


class Refused(Exception):
    pass


def _sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def frozen_manifests():
    """{set name: {file: sha256}} from heldout/MANIFEST.json, for the sets scored after approval (raw/ left out)."""
    sets = json.loads((gate.ROOT / "heldout" / "MANIFEST.json").read_text())["sets"]
    return {s["name"]: {k: v for k, v in s["sha256"].items() if not k.startswith("raw/")}
            for s in sets if s["name"] in AFTER_APPROVAL}


def score_after_approval(approval_file, set_name, heldout_root=HELDOUT_ROOT, manifests=None, out=print,
                         dev_clean=gate.DEV_CLEAN, heldout_dir=gate.HELDOUT, manifest=None, contract=gate.CONTRACT,
                         approved_dir=gate.APPROVED):
    if set_name not in AFTER_APPROVAL:
        raise Refused(f"refused: {set_name} is not scored here; only {', '.join(AFTER_APPROVAL)} are scored after "
                      f"approval (yellow October is scored by the run, before the gate)")
    rec = json.loads(Path(approval_file).read_text())
    if rec.get("decision") != "approve":
        raise Refused(f"refused: this record is not an approval (it is a {rec.get('decision')!r}); nothing was scored")
    changed = gate.verify(rec, dev_clean=dev_clean, heldout_dir=heldout_dir, contract=contract,
                          approved_dir=approved_dir, manifest=manifest)
    if changed:
        raise Refused("refused: the approval no longer counts, so nothing was scored:\n- " + "\n- ".join(changed))
    h = Path(heldout_root) / set_name
    cols = list(pd.read_parquet(h / "clean.parquet").columns)
    if cols != rec["table_columns"]:
        raise Refused(f"refused: these checks were approved for another table ({', '.join(rec['table_columns'])}), "
                      f"not {set_name} ({', '.join(cols)})")
    want = (manifests if manifests is not None else frozen_manifests())[set_name]
    have = {str(f.relative_to(h)): _sha(f) for f in sorted(h.rglob("*"))
            if f.is_file() and (f.name == "clean.parquet" or f.parent.name == "planted")}
    bad = sorted(k for k in set(want) | set(have) if want.get(k) != have.get(k))
    if bad:
        raise Refused(f"refused: {set_name} differs from heldout/MANIFEST.json: {', '.join(bad)}")
    d = Path(approved_dir) / rec["run_id"]
    result_file = d / f"heldout-{set_name}.json"
    if result_file.exists():
        raise Refused(f"refused: {set_name} was already scored once for this approval ({result_file}); it is scored once")

    res = score(d / "checks.py", h / "clean.parquet", h / "planted", after_approval=True)
    res.update(scored=dt.datetime.now().astimezone().isoformat(timespec="seconds"),
               set={"name": set_name, "sha256": have},
               approval={"run_id": rec["run_id"], "time": rec["time"], "view_sha256": rec["view_sha256"],
                         "checks_sha256": rec["bound_to"]["checks_sha256"]})
    result_file.write_text(json.dumps(res, indent=1, default=str) + "\n")
    out(f"{set_name}: {res['caught']}/{res['total']} caught, clean copy {'passes' if res['clean']['pass'] else 'FAILS'}"
        f" ({res['clean']['flagged_rows']} good rows flagged); recorded in {result_file}")
    return res


def main(argv=None):
    ap = argparse.ArgumentParser(description="Score February 2025 or green, once, after approval.")
    ap.add_argument("approval", help="approved/<run>/approval.json")
    ap.add_argument("set", choices=AFTER_APPROVAL)
    a = ap.parse_args(argv)
    try:
        score_after_approval(a.approval, a.set, manifest=gate.live_manifest())
        return 0
    except Refused as e:
        print(e)
        return 1


if __name__ == "__main__":
    sys.exit(main())
