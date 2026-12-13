"""The gate's commands. Only `decide` records a human decision, and only Siddi runs it.

    python -m js5 propose <run_id>                       build runs/<run>/js5/proposal.json from the run
    python -m js5 show <run_id> [--proposal PATH]        print the shortlist and its evidence for review
    python -m js5 decide <run_id> approve|refuse|defer|escalate|revoke --by "Siddi Kommuri" [--note TEXT]
    python -m js5 check <run_id> [--proposal PATH]       does an approval count for this proposal right now?
    python -m js5 release <run_id> [--proposal PATH]     write the released shortlist ONLY if an approval counts
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from js4 import policy

from . import gate, proposal

APPROVALS = "evidence/approvals/approvals.jsonl"


def _cfg() -> dict:
    return json.loads(policy.check_read("config/gate.json").read_text(encoding="utf-8"))


def _load(run_id: str, path: str | None) -> dict:
    p = path or f"runs/{run_id}/js5/proposal.json"
    return json.loads(policy.check_read(p).read_text(encoding="utf-8"))


def _records() -> list[dict]:
    p = policy.ROOT / APPROVALS
    return [json.loads(x) for x in p.read_text(encoding="utf-8").splitlines() if x.strip()] if p.exists() else []


def show(prop: dict) -> None:
    print(f"run {prop['run_id']}  fingerprint {prop['fingerprint']}  created {prop['created_at']}  "
          f"expires {prop['expires_at']}")
    print(f"evaluated {prop['evaluated']}: " + ", ".join(f"{k} {v}" for k, v in prop["counts"].items()))
    for status in gate.STATUSES:
        rows = [x for x in prop["items"] if x["gate_status"] == status]
        if rows:
            print(f"\n{status.upper()} ({len(rows)})")
        for x in rows:
            print(f"  {x['key']:26} {x['title'][:48]:48} | {x['location'][:34]:34} | rules {x['rules_verdict']} "
                  f"claude {x['claude_verdict']} | live {x['liveness']} @ {x['liveness_checked_at']}")
            print(f"  {'':26} -> {x['gate_reason']}")


def main(argv=None) -> int:
    for s in (sys.stdout, sys.stderr):
        s.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(prog="python -m js5")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("claims")
    sub.add_parser("links")
    e = sub.add_parser("evalset")
    e.add_argument("name", help="output folder under evidence/evalset/")
    for name in ("propose", "show", "check", "release"):
        c = sub.add_parser(name)
        c.add_argument("run_id")
        if name != "propose":
            c.add_argument("--proposal")
    d = sub.add_parser("decide")
    d.add_argument("run_id")
    d.add_argument("decision", choices=("approve", "refuse", "defer", "escalate", "revoke"))
    d.add_argument("--by", required=True)
    d.add_argument("--note", default="")
    d.add_argument("--proposal")
    a = ap.parse_args(argv)
    cfg = _cfg()

    if a.cmd == "links":
        from . import links
        rows = links.check()
        bad = [r for r in rows if r["status"] in ("BROKEN", "MISMATCH", "UNCHECKED")]
        for r in bad:
            print(f"  {r['status']:9} {r['doc']}: [{r['text']}]({r['target']})  {r['detail']}")
        print(f"{len(rows)} links, {len(bad)} not OK")
        return 1 if bad else 0
    if a.cmd == "claims":
        from . import claims
        rows = claims.build()
        for r in rows:
            print(f"  {r['status']:12} {r['id']:5} {r['text'][:70]}  ({r['detail']})")
        return 0 if all(r["status"] == "SUPPORTED" for r in rows) else 1
    if a.cmd == "evalset":
        from . import evalset
        r = evalset.run(a.name)
        print(f"evaluation set: {r['evaluated']} evaluated, {r['skipped']} skipped, {r['fooled']} FOOLED the agent")
        return 0
    if a.cmd == "propose":
        show(proposal.propose(a.run_id, cfg))
        return 0
    prop = _load(a.run_id, getattr(a, "proposal", None))
    if a.cmd == "show":
        show(prop)
        return 0
    if a.cmd == "decide":
        rec = gate.record(a.decision, prop, a.by, a.note)
        rec["proposal_file"] = a.proposal or f"runs/{a.run_id}/js5/proposal.json"
        path = policy.check_write(APPROVALS)
        path.parent.mkdir(parents=True, exist_ok=True)
        with open(path, "a", encoding="utf-8", newline="\n") as f:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")
        # The approved evidence itself, kept beside the record, so an independent check can say WHAT changed later.
        snap = policy.ROOT / "evidence" / "approvals" / f"{prop['fingerprint']}.json"
        if not snap.exists():
            policy.write_bytes(snap, (json.dumps(prop, indent=1, ensure_ascii=False) + "\n").encode("utf-8"))
        print(f"recorded: {a.decision} by {a.by} for fingerprint {prop['fingerprint'][:16]}… at {rec['at']}")
        return 0
    counts, why = gate.approval_counts(_records(), prop, cfg["approvers"])
    print(("APPROVAL COUNTS: " if counts else "NO VALID APPROVAL: ") + " | ".join(why))
    if a.cmd == "check":
        return 0 if counts else 1
    if not counts:                                        # release
        print("release refused: the shortlist is not released without a counting approval")
        return 1
    out = {"released_at": gate._iso(gate._now()), "run_id": prop["run_id"], "fingerprint": prop["fingerprint"],
           "approved": why[0], "shortlist": [x for x in prop["items"] if x["key"] in prop["shortlist"]]}
    target = Path("runs") / a.run_id / "js5" / f"released-{prop['fingerprint'][:12]}.json"
    policy.write_bytes(target, (json.dumps(out, indent=1, ensure_ascii=False) + "\n").encode("utf-8"))
    print(f"released {len(out['shortlist'])} postings -> {target.as_posix()}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
