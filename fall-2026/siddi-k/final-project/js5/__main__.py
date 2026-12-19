"""The gate's commands. Only `decide` records a human decision, and only Siddi runs it.

    python -m js5 propose <run_id>                       build runs/<run>/js5/proposal.json from the run
    python -m js5 show <run_id> [--proposal PATH]        print the shortlist and its evidence for review
    python -m js5 decide <run_id> approve|refuse|defer|escalate|revoke --by "Siddi Kommuri" [--note TEXT]
    python -m js5 check <run_id> [--proposal PATH]       does an approval count for this proposal right now?
    python -m js5 release <run_id> [--proposal PATH]     write the released shortlist ONLY if an approval counts
    python -m js5 rebuild <run_id> --proposal PATH --out PATH   classify again from the evidence as it is now;
                                                         a new fingerprint that needs a new decision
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
    """The approval log as written. Records from before the `seeded` field existed (12:48Z and 13:54Z on 2026-12-13)
    are not rewritten; their kind is read from the `_seeded_change` label inside the snapshot of what was approved."""
    p = policy.ROOT / APPROVALS
    recs = [json.loads(x) for x in p.read_text(encoding="utf-8").splitlines() if x.strip()] if p.exists() else []
    for r in recs:
        if "seeded" not in r:
            snap = policy.ROOT / "evidence" / "approvals" / f"{r['fingerprint']}.json"
            r["seeded"] = gate.is_seeded(json.loads(snap.read_text(encoding="utf-8"))) if snap.exists() else None
    return recs


def write_new(path: Path, data: bytes) -> bool:
    """Create `path` with `data`; if it already exists, leave it untouched and return False (open mode "x")."""
    path.parent.mkdir(parents=True, exist_ok=True)
    try:
        with open(path, "xb") as f:
            f.write(data)
    except FileExistsError:
        return False
    return True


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
    again = [x for x in prop["items"] if x.get("reconsidered")]
    if again:                                    # D3: why it was deferred, what changed, and where it stands now
        print(f"\nRECONSIDERED ({len(again)}): postings deferred in an earlier run, looked at again")
        for x in again:
            r = x["reconsidered"]
            print(f"  {x['key']:26} deferred in {r['from_run']}: {r['deferred_reason']}")
            if not r["fresh_evidence"]:
                print(f"  {'':26}   no fresh evidence: not found in this run")
            for c in r["changes"]:
                before, after = c["before"], c["after"]
                if c["field"] == "content_sha256":
                    before, after = str(before)[:12] + "…", str(after)[:12] + "…"
                print(f"  {'':26}   {c['field']}: {before} -> {after}")
            if r["fresh_evidence"] and not r["changes"]:
                print(f"  {'':26}   nothing changed but the check time")
            print(f"  {'':26}   now: {x['gate_status']} (rules {x.get('rules_verdict')}, claude {x.get('claude_verdict')}, "
                  f"live {x.get('liveness')} @ {x.get('liveness_checked_at')})")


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
    rb = sub.add_parser("rebuild")
    rb.add_argument("run_id")
    rb.add_argument("--proposal", required=True)
    rb.add_argument("--out", required=True)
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
        # Named by the fingerprint recomputed from the evidence, not the file's stored field (controlled-failure fix).
        snap = policy.ROOT / "evidence" / "approvals" / f"{rec['fingerprint']}.json"
        if not snap.exists():
            policy.write_bytes(snap, (json.dumps(prop, indent=1, ensure_ascii=False) + "\n").encode("utf-8"))
        if rec["fingerprint"] != prop["fingerprint"]:
            print("warning: this file's stored fingerprint is stale; the record names the evidence as it is now")
        print(f"recorded: {a.decision} by {a.by} for fingerprint {rec['fingerprint'][:16]}… at {rec['at']}")
        return 0
    if a.cmd == "rebuild":
        new = gate.rebuild(prop, cfg)
        if "_seeded_change" in prop:            # a rebuild of a seeded copy stays labelled as seeded
            new = {"_seeded_change": {**prop["_seeded_change"], "rebuilt_from": a.proposal}, **new}
        policy.write_bytes(Path(a.out), (json.dumps(new, indent=1, ensure_ascii=False) + "\n").encode("utf-8"))
        show(new)
        print(f"\nwrote {a.out}  (a new proposal: earlier approvals do not carry over)")
        return 0
    # APPROVAL.md §2c: a change in the boards in scope ends an approval. The boards in scope now are the ones the agent
    # is configured to watch (config/sources.json). Before 10:15 ET on 2026-12-13 this was not passed, so the check
    # existed only in a unit test (reviewer finding 4, evidence/audit/reviewer-findings.md).
    sources = json.loads(policy.check_read("config/sources.json").read_text(encoding="utf-8"))
    in_scope = [f"{b['board']}:{b['system']}" for b in sources["boards"]]
    counts, why = gate.approval_counts(_records(), prop, cfg["approvers"], boards_in_scope=in_scope)
    print(("APPROVAL COUNTS: " if counts else "NO VALID APPROVAL: ") + " | ".join(why))
    if a.cmd == "check":
        return 0 if counts else 1
    if not counts:                                        # release
        print("release refused: the shortlist is not released without a counting approval")
        return 1
    fp = gate.current_fingerprint(prop)                  # what was actually checked, not the stored field
    now = gate._now()
    # Reviewer finding 1 (Siddi, ~21:35 ET): look at the boards again immediately before releasing.
    from . import recheck as rc
    rdir = Path("runs") / a.run_id / "js5" / f"release-recheck-{now.strftime('%Y%m%dT%H%M%SZ')}"
    recs, list_errors = rc.recheck(prop, policy.check_write(rdir))
    blockers = gate.release_blockers(recs)
    policy.write_bytes(rdir / "recheck.json", (json.dumps({"at": gate._iso(now), "fingerprint": fp, "records": recs,
                       "board_list_errors": list_errors, "blockers": blockers}, indent=1, ensure_ascii=False)
                       + "\n").encode("utf-8"))
    for r in recs:
        print(f"  re-checked {r['key']}: on list {r.get('on_today_list')}, lookup {r.get('lookup')} -> {r['verdict']}")
    if blockers:
        print("release refused: " + " | ".join(blockers))
        print("a refreshed proposal and a new approval are needed (reviewer finding 1); evidence: " + rdir.as_posix())
        return 1
    out = {"released_at": gate._iso(now), "run_id": prop["run_id"], "fingerprint": fp,
           "approved": why[0], "liveness_rechecked": rdir.as_posix() + "/recheck.json",
           "shortlist": [x for x in prop["items"] if x["key"] in prop["shortlist"]]}
    # Siddi's recovery decision 1 (CONTROLLED-FAILURE.md): every release is its own file and none is ever overwritten.
    rel = Path("runs") / a.run_id / "js5" / f"released-{fp[:12]}-{now.strftime('%Y%m%dT%H%M%SZ')}.json"
    real = policy.check_write(rel)
    if not write_new(real, (json.dumps(out, indent=1, ensure_ascii=False) + "\n").encode("utf-8")):
        print(f"release refused: {rel.as_posix()} already exists, and an earlier release is never overwritten")
        return 1
    print(f"released {len(out['shortlist'])} postings -> {rel.as_posix()}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
