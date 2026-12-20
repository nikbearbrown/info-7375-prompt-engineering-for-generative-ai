"""The gate's commands. Only `sign` records a decision that can count, and only Siddi can run it: ssh-keygen asks
for the passphrase of Siddi's own key in Siddi's own terminal (D4).

    python -m js5 propose <run_id> [--reconsider PREV_RUN]   build runs/<run>/js5/proposal.json from the run; with
                                                         --reconsider, every posting PREV_RUN deferred is looked at again
    python -m js5 show <run_id> [--proposal PATH]        print the shortlist and its evidence for review
    python -m js5 sign <run_id> approve|refuse|defer|escalate|revoke --key PATH [--note TEXT]   a SIGNED decision
    python -m js5 hold <run_id> [--note TEXT]            an UNSIGNED revoke: holds release as a precaution until a
                                                         signed approval made after it, or a signed revoke (reading 8)
    python -m js5 check <run_id> [--proposal PATH]       does an approval count for this proposal right now?
    python -m js5 release <run_id> [--proposal PATH]     write the released shortlist ONLY if an approval counts
    python -m js5 rebuild <run_id> --proposal PATH --out PATH   classify again from the evidence as it is now;
                                                         a new fingerprint that needs a new decision
    python -m js5 evalset --set dev [--replay DIR]       run the agent over the frozen development set
    python -m js5 evalset --set heldout --final          the held-out set: final runs only, each one logged
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

from js4 import policy

from . import gate, history, proposal, signing

APPROVALS = "evidence/approvals/approvals.jsonl"
# Siddi, D17: "Keep all seeded evidence separate from the real proposals and approval records." A seeded proposal
# (one with a `_seeded_change` label) has its own register and release folder; the gate reads only the register of
# the proposal's kind, so a seeded record is never even read for a real proposal.
SEEDED_REGISTER = "evidence/controlled-failure/approvals"


def _safe(text: str, key: str | None = None) -> str:
    """Text for the refusal log without private paths: a key by its file name, the home folder as ~ (D22 finding 7:
    "without exposing sensitive information")."""
    text = str(text)
    if key:
        for spelling in (str(Path(key)), Path(key).as_posix(), key):
            text = text.replace(spelling, Path(key).name)
    home = Path.home()
    for spelling in (str(home), home.as_posix()):
        text = text.replace(spelling, "~")
    return text


def _refused(prop: dict, action: str, target: str, reason: str, key: str | None = None) -> int:
    """Log a blocked release or a refused signing (review finding 7, D22), then return the exit code 1. A seeded
    proposal's refusals are kept with the other seeded evidence, never in the real refusal log (D17)."""
    log = Path(SEEDED_REGISTER).parent / "refusals.jsonl" if gate.is_seeded(prop) else None
    policy.log_refusal(action, _safe(target, key), _safe(reason, key), log=log)
    return 1


def _register(prop: dict) -> Path:
    """The folder holding approval records and decided snapshots for this kind of proposal."""
    return Path(SEEDED_REGISTER) if gate.is_seeded(prop) else Path(APPROVALS).parent


def _release_base(prop: dict, run_id: str) -> Path:
    """Where release writes its recheck and released files: never the real run folder for a seeded proposal."""
    return Path("evidence") / "controlled-failure" / run_id if gate.is_seeded(prop) else Path("runs") / run_id / "js5"


def _cfg() -> dict:
    return json.loads(policy.check_read("config/gate.json").read_text(encoding="utf-8"))


def _gate_cfg(cfg: dict) -> dict:
    """The gate config with the allowed signers file as a real path (checked by the read policy)."""
    return {**cfg, "allowed_signers": str(policy.check_read(cfg.get("allowed_signers", "config/allowed_signers")))}


def _record(rec: dict, prop: dict, proposal_file: str) -> None:
    """Append a decision to the approval log (append-only) and keep the decided evidence beside it, once."""
    rec["proposal_file"] = proposal_file
    reg = _register(prop)
    policy.append_line(reg / "approvals.jsonl", json.dumps(rec, ensure_ascii=False))
    snap = policy.ROOT / reg / f"{rec['fingerprint']}.json"
    if not snap.exists():
        policy.write_new(snap, (json.dumps(prop, indent=1, ensure_ascii=False) + "\n").encode("utf-8"))


def _load(run_id: str, path: str | None) -> dict:
    p = path or f"runs/{run_id}/js5/proposal.json"
    return json.loads(policy.check_read(p).read_text(encoding="utf-8"))


def _records(prop: dict) -> list[dict]:
    """The approval log as written. Records from before the `seeded` field existed (12:48Z and 13:54Z on 2026-12-13)
    are not rewritten; their kind is read from the `_seeded_change` label inside the snapshot of what was approved."""
    reg = policy.ROOT / _register(prop)
    p = reg / "approvals.jsonl"
    recs = [json.loads(x) for x in p.read_text(encoding="utf-8").splitlines() if x.strip()] if p.exists() else []
    for r in recs:
        if "seeded" not in r:
            snap = reg / f"{r['fingerprint']}.json"
            r["seeded"] = gate.is_seeded(json.loads(snap.read_text(encoding="utf-8"))) if snap.exists() else None
    return recs


def _earlier(prop: dict, cfg: dict) -> dict:
    """Earlier signed decisions on proposals that shortlisted a posting in this one (review finding 3, D22)."""
    reg = policy.ROOT / _register(prop)
    signers = _gate_cfg(cfg)["allowed_signers"]

    def snapshot(fp):
        if not isinstance(fp, str) or not re.fullmatch(r"[0-9a-f]{64}", fp) or not (reg / f"{fp}.json").is_file():
            return None
        return json.loads(policy.check_read(reg / f"{fp}.json").read_text(encoding="utf-8"))
    return history.earlier(prop, _records(prop), snapshot, lambda r: signing.verify(r, signers))


def write_new(path: Path, data: bytes) -> bool:
    """Create `path` with `data`; if it already exists, leave it untouched and return False (open mode "x")."""
    path.parent.mkdir(parents=True, exist_ok=True)
    try:
        with open(path, "xb") as f:
            f.write(data)
    except FileExistsError:
        return False
    return True


def _deferred_item(run_id: str, key: str, cache: dict) -> dict | None:
    """The posting as the earlier run's proposal stored it, to tell a field it never recorded from a change."""
    if run_id not in cache:
        p = policy.ROOT / "runs" / run_id / "js5" / "proposal.json"
        cache[run_id] = ({x["key"]: x for x in json.loads(policy.check_read(p).read_text(encoding="utf-8"))["items"]}
                         if p.is_file() else None)
    return (cache[run_id] or {}).get(key)


def show(prop: dict, earlier: dict | None = None) -> None:
    print(f"run {prop['run_id']}  fingerprint {prop['fingerprint']}  created {prop['created_at']}  "
          f"expires {prop['expires_at']}")
    print(f"evaluated {prop['evaluated']}: " + ", ".join(f"{k} {v}" for k, v in prop["counts"].items()))
    for line in history.lines(earlier or {}):     # review finding 3 (D22): before the statuses, so it is seen first
        print(line)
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
        cache: dict = {}
        for x in again:
            r = x["reconsidered"]
            print(f"  {x['key']:26} deferred in {r['from_run']}: {r['deferred_reason']}")
            if not r["fresh_evidence"]:
                print(f"  {'':26}   no fresh evidence: not found in this run")
            then = _deferred_item(r["from_run"], x["key"], cache)
            # Review finding 8 (D22): a field the earlier run did not record is "not recorded", never a change. A
            # proposal built before the fix stored it as a change from None; the earlier proposal tells them apart.
            real = [c for c in r["changes"] if not (then is not None and c["field"] not in then)]
            missing = list(r.get("not_recorded") or []) + [c["field"] for c in r["changes"] if c not in real]
            for c in real:
                before, after = c["before"], c["after"]
                if c["field"] == "content_sha256":
                    before, after = str(before)[:12] + "…", str(after)[:12] + "…"
                print(f"  {'':26}   {c['field']}: {before} -> {after}")
            for f in missing:
                print(f"  {'':26}   {f}: not recorded in {r['from_run']} (not a change)")
            if len(real) < len(r["changes"]):
                print(f"  {'':26}   note: this proposal was built before review finding 8, so its stored reason "
                      "counted that as new evidence")
            if r["fresh_evidence"] and not real:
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
    e.add_argument("--set", required=True, choices=("dev", "heldout"))
    e.add_argument("--final", action="store_true", help="the one purpose the held-out set may be used for")
    e.add_argument("--replay", help="reuse the Claude judgments saved in this earlier evalset folder (no live calls)")
    ej = sub.add_parser("evalset-js5")
    ej.add_argument("name", help="JS5's original set (config/evalset.json); output folder under evidence/evalset/")
    for name in ("propose", "show", "check", "release"):
        c = sub.add_parser(name)
        c.add_argument("run_id")
        if name != "propose":
            c.add_argument("--proposal")
        else:
            c.add_argument("--reconsider", metavar="PREV_RUN", help="look again at every posting PREV_RUN deferred")
    rb = sub.add_parser("rebuild")
    rb.add_argument("run_id")
    rb.add_argument("--proposal", required=True)
    rb.add_argument("--out", required=True)
    s = sub.add_parser("sign")
    s.add_argument("run_id")
    s.add_argument("decision", choices=signing.DECISIONS)
    s.add_argument("--key", required=True, help="Siddi's passphrase-protected private key (kept outside this folder)")
    s.add_argument("--note", default="")
    s.add_argument("--proposal")
    hd = sub.add_parser("hold")
    hd.add_argument("run_id")
    hd.add_argument("--note", default="")
    hd.add_argument("--proposal")
    a = ap.parse_args(argv)
    cfg = _cfg()

    if a.cmd == "links":
        from . import links
        docs = links.documents()
        rows = links.check()
        bad = [r for r in rows if r["status"] in links.NOT_OK]
        for r in bad:
            print(f"  {r['status']:9} {r['doc']}: [{r['text']}]({r['target']})  {r['detail']}")
        print(f"{len(docs)} documents, {len(rows)} links, {len(bad)} not OK")
        if not docs:                                      # review finding 5 (D22): nothing checked is not a pass
            print("not OK: no documents found, so no link was checked")
            return 1
        return 1 if bad else 0
    if a.cmd == "claims":
        from . import claims
        try:
            rows = claims.build()
        except claims.NothingToCheck as e:              # review finding 5 (D22): a reason, not a traceback
            print(f"not OK: {e}")
            return 1
        for r in rows:
            print(f"  {r['status']:12} {r['id']:5} {r['text'][:70]}  ({r['detail']})")
        return 0 if all(r["status"] == "SUPPORTED" for r in rows) else 1
    if a.cmd == "evalset-js5":
        from . import evalset
        r = evalset.run(a.name)
        print(f"evaluation set: {r['evaluated']} evaluated, {r['skipped']} skipped, {r['fooled']} FOOLED the agent")
        return 0
    if a.cmd == "evalset":
        from . import evalset
        try:
            r = evalset.run_set(a.set, "final" if a.final else "development", replay=a.replay)
        except evalset.HeldOutRefused as e:              # load_set has already written it to the refusal log
            print(f"refused: {e}; develop and tune on --set dev")
            return 1
        except evalset.EvalSetChanged as e:
            print(f"refused: {e}")
            return 1
        s = r["score"]
        rate = lambda v: "n/a" if v is None else f"{v:.2f}"
        print(f"{a.set}: {s['total']} postings; suitable and live {s['suitable_live']}: found {s['found']} "
              f"{s['found_ids']}, incorrectly rejected {s['incorrectly_rejected']} {s['incorrectly_rejected_ids']}, "
              f"held for a person {s['held_for_a_person']} {s['held_for_a_person_ids']}; recall {rate(s['recall'])}, "
              f"false-rejection rate {rate(s['false_rejection_rate'])}; false keeps {s['false_keeps']} "
              f"{s['false_keep_ids']}; correct {s['correct']}/{s['total']}")
        if r.get("final_run"):
            fr = r["final_run"]
            why = ", ".join(fr["changed_files"]) + ("; the first final run recorded no code hashes, so a code change "
                                                    "cannot be ruled out" if fr.get("code_not_recorded_in_first_final_run")
                                                    else "")
            print(f"final run #{fr['number']}" + (f"; FLAGGED: the agent changed since the first final run "
                                                 f"({why.strip('; ')}), so this is not a clean held-out measure"
                                                 if fr["agent_changed_since_first_final_run"] else ""))
        print(f"saved: {r['out_dir']}/results.json  (Claude judgments: {r['claude_judgments']})")
        return 0
    if a.cmd == "propose":
        new = proposal.propose(a.run_id, cfg, reconsider_from=a.reconsider)
        show(new, _earlier(new, cfg))
        return 0
    prop = _load(a.run_id, getattr(a, "proposal", None))
    if a.cmd == "show":
        show(prop, _earlier(prop, cfg))
        return 0
    pfile = getattr(a, "proposal", None) or f"runs/{a.run_id}/js5/proposal.json"
    if a.cmd == "sign":
        # The approved evidence is kept beside the record, so an independent check can say WHAT changed later; it is
        # named by the fingerprint recomputed from the evidence, not the file's stored field (JS5 controlled failure).
        target = f"{pfile} ({a.decision}, key {Path(a.key).name})"
        expired = gate.expired_reason(prop, gate._now())      # review finding 4 (D22): before the key is touched
        if expired:
            print(f"refused: {expired}; nothing was signed")
            return _refused(prop, "sign", target, f"{expired}; nothing was signed")
        try:
            if not signing.key_is_encrypted(a.key):
                why = f"{Path(a.key).name} has no passphrase; approvals must be signed with a passphrase-protected key"
                print(f"refused: {why}")
                return _refused(prop, "sign", target, why, key=a.key)
            for line in history.lines(_earlier(prop, cfg)):     # review finding 3 (D22): seen before signing
                print(line)
            rec = signing.unsigned_record(a.decision, prop, cfg["approvers"][0], a.note)
            print(f"signing as {rec['approver']}: {a.decision} for run {rec['run_id']}, fingerprint "
                  f"{rec['fingerprint'][:16]}…, at {rec['signed_at']}; ssh-keygen will ask for your key's passphrase")
            rec["signature"] = signing.sign(signing.payload(rec), a.key)
        except signing.SigningRefused as e:
            print(f"refused: {e}")
            return _refused(prop, "sign", target, str(e), key=a.key)
        ok, msg = signing.verify(rec, _gate_cfg(cfg)["allowed_signers"])
        if not ok:
            why = f"not recorded: the signature does not verify against config/allowed_signers ({msg})"
            print(why)
            return _refused(prop, "sign", target, why, key=a.key)
        _record(rec, prop, pfile)
        if rec["fingerprint"] != prop["fingerprint"]:
            print("warning: this file's stored fingerprint is stale; the record names the evidence as it is now")
        print(f"recorded: signed {a.decision} by {rec['approver']} ({msg})")
        return 0
    if a.cmd == "hold":
        rec = signing.unsigned_record("revoke", prop, cfg["approvers"][0], a.note)
        _record(rec, prop, pfile)
        print(f"recorded: UNSIGNED revoke at {rec['signed_at']}: release of this proposal is held as a precaution "
              "until a signed approval made after it, or a signed revoke makes it permanent")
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
    counts, why = gate.approval_counts(_records(prop), prop, _gate_cfg(cfg), boards_in_scope=in_scope)
    print(("APPROVAL COUNTS: " if counts else "NO VALID APPROVAL: ") + " | ".join(why))
    if a.cmd == "check":
        return 0 if counts else 1
    if not counts:                                        # release
        print("release refused: the shortlist is not released without a counting approval")
        return _refused(prop, "release", pfile, "the shortlist is not released without a counting approval: "
                        + " | ".join(why))
    fp = gate.current_fingerprint(prop)                  # what was actually checked, not the stored field
    now = gate._now()
    # Reviewer finding 1 (Siddi, ~21:35 ET): look at the boards again immediately before releasing.
    from . import recheck as rc
    rdir = _release_base(prop, a.run_id) / f"release-recheck-{now.strftime('%Y%m%dT%H%M%SZ')}"
    recs, list_errors = rc.recheck(prop, policy.check_write(rdir))
    blockers = gate.release_blockers(recs) + gate.text_blockers(recs)      # + review finding 1 (D22)
    policy.write_bytes(rdir / "recheck.json", (json.dumps({"at": gate._iso(now), "fingerprint": fp, "records": recs,
                       "board_list_errors": list_errors, "blockers": blockers}, indent=1, ensure_ascii=False)
                       + "\n").encode("utf-8"))
    for r in recs:
        print(f"  re-checked {r['key']}: on list {r.get('on_today_list')}, lookup {r.get('lookup')} -> {r['verdict']}")
    if blockers:
        print("release refused: " + " | ".join(blockers))
        print("a refreshed proposal and a new approval are needed (reviewer finding 1); evidence: " + rdir.as_posix())
        return _refused(prop, "release", pfile, " | ".join(blockers) + "; recheck evidence: " + rdir.as_posix())
    out = {"released_at": gate._iso(now), "run_id": prop["run_id"], "fingerprint": fp,
           "approved": why[0], "liveness_rechecked": rdir.as_posix() + "/recheck.json",
           "shortlist": [x for x in prop["items"] if x["key"] in prop["shortlist"]]}
    # Siddi's recovery decision 1 (CONTROLLED-FAILURE.md): every release is its own file and none is ever overwritten.
    rel = _release_base(prop, a.run_id) / f"released-{fp[:12]}-{now.strftime('%Y%m%dT%H%M%SZ')}.json"
    real = policy.check_write(rel)
    if not write_new(real, (json.dumps(out, indent=1, ensure_ascii=False) + "\n").encode("utf-8")):
        print(f"release refused: {rel.as_posix()} already exists, and an earlier release is never overwritten")
        return _refused(prop, "release", pfile, f"{rel.as_posix()} already exists, and an earlier release is never "
                        "overwritten")
    print(f"released {len(out['shortlist'])} postings -> {rel.as_posix()}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
