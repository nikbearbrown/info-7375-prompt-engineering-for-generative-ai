"""python -m js5 propose  <run dir> [--notes memory/notes.json] [--label L]
python -m js5 record   <proposal> --decision approve --fp8 XXXXXXXX --quote "..."   (Hemanth's words, verbatim)
python -m js5 release  <proposal>                 the predicate P1-P7, then release-time liveness
python -m js5 evalset  <run dir>                  the should-skip set: what got through
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from . import ROOT, gate

APPROVALS = ROOT / "approvals" / "approvals.jsonl"


def _p(path):
    p = Path(path)
    return p if p.is_absolute() else ROOT / p


def show(prop: dict, path: Path):
    fp = gate.fingerprint(prop["binding"])
    c = prop["counts"]
    print(f"{path.relative_to(ROOT)}\n  {prop['header']} | fingerprint {fp[:8]}… ({fp})")
    print(f"  expires {prop['binding']['expires_at']}")
    print(f"  evaluated {c['evaluated']}: skipped by filter {c['skipped_filter']}, by gate {c['skipped_gate']}, "
          f"deferred {c['deferred']} (over budget {c['deferred_over_budget']}), escalated {c['escalated']}, "
          f"proposed {c['proposed']}; skip rate {c['skip_rate']:.1%}")
    for it in prop["items_detail"]:
        print(f"  {it['rank']:>2}. {it['title'][:70]} | {it['location'][:40]} | {it['url']}")
    for e in prop["not_proposed"]["escalate"]:
        print(f"  ESCALATED to {e['escalate_to']}: {e['title'][:60]}")


def cmd_propose(a):
    prop = gate.build_proposal(_p(a.run_dir), _p(a.notes), label=a.label)
    f = gate.save_proposal(prop, _p(a.out) if a.out else None)
    show(prop, f)
    return 0


def cmd_record(a):
    f = _p(a.proposal)
    prop = json.loads(f.read_text())
    fp = gate.fingerprint(prop["binding"])
    rec = gate.record(APPROVALS, f, a.approver, a.decision, a.fp8, a.quote, fp)
    print(json.dumps(rec, indent=1, ensure_ascii=False))
    return 0


def cmd_release(a):
    f = _p(a.proposal)
    prop = json.loads(f.read_text())
    rel = gate.release(f, APPROVALS, a.run or prop["binding"]["scope"]["run_id"],
                       out_dir=_p(a.out) if a.out else None)
    print(f"{rel['verdict'].upper()}: {rel['reason']}\n  record: {rel['file']}")
    for x in rel.get("release_time_checks", []):
        print(f"   {'live' if x['live'] else 'NOT LIVE'}: {x['key']} ({x['how']})")
    return 0 if rel["verdict"] == "released" else 3


def cmd_narrow(a):
    f = _p(a.proposal)
    new = gate.narrow(json.loads(f.read_text()), [int(x) for x in a.drop.split(",")])
    show(new, gate.save_proposal(new))
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(prog="js5")
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("propose"); s.add_argument("run_dir"); s.add_argument("--notes", default="memory/notes.json")
    s.add_argument("--label", default=""); s.add_argument("--out"); s.set_defaults(f=cmd_propose)
    s = sub.add_parser("record"); s.add_argument("proposal"); s.add_argument("--decision", required=True,
        choices=["approve", "refuse", "defer", "narrow", "revoke"]); s.add_argument("--fp8", required=True)
    s.add_argument("--quote", required=True); s.add_argument("--approver", default="Hemanth Rayudu")
    s.set_defaults(f=cmd_record)
    s = sub.add_parser("release"); s.add_argument("proposal"); s.add_argument("--run"); s.add_argument("--out")
    s.set_defaults(f=cmd_release)
    s = sub.add_parser("narrow"); s.add_argument("proposal"); s.add_argument("--drop", required=True)
    s.set_defaults(f=cmd_narrow)
    s = sub.add_parser("evalset"); s.add_argument("run_dir"); s.set_defaults(f=lambda a: __import__("js5.evalset", fromlist=["x"]).main(a))
    a = ap.parse_args(argv)
    return a.f(a)
