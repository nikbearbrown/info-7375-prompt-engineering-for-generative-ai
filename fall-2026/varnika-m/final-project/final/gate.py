"""The final gate: JS5's gate (js5/gate.py, copied here and changed) plus A1 at apply (CONTRACT.md section 2).

    python3 -m final.gate show RUN                         # the review sheet
    python3 -m final.gate decide RUN [--previous FILE]     # Varnika, at a real terminal; logs the decision file's hash
    python3 -m final.gate apply RUN --recheck RECHECK_RUN  # Varnika, at a real terminal: A1a, A1b, A2-A9; writes once
    python3 -m final.gate revoke RUN                       # Varnika, at a real terminal: the approval stops counting
    python3 -m final.gate pause | resume                   # A8 (anyone may pause; only Varnika, at a terminal, resumes)
    python3 -m final.gate status RUN

What changed from js5/gate.py (final/gate-changes.diff shows every line):
  - decide logs `decision_sha256` (the SHA-256 of the decision file's bytes), `terminal: true` and the gate's name;
  - apply checks A1a (a logged decide event bound to the decision file's bytes now) and A1b (apply itself at a real
    terminal, the approver's name typed there). A decision written by any other program, or edited after decide,
    never writes the list. The plain commands refuse a shell with no terminal, such as Claude Code's. That is a speed
    bump, not a wall: code running as the same user can import this module and pass its own `isatty` and `ask`, or
    open a pseudo-terminal (review finding 2, review/JUDGMENTS.md);
  - apply logs `written_sha256`, the SHA-256 of the list it wrote, so the trail audit can tell an edited list from the
    one the gate wrote (review finding 3);
  - every record names paths relative to this folder (FINDINGS.md F8).

The agent never applies, emails, messages or logs in. "apply" means only: write the apply-later list.
"""

import argparse
import json
import sys
from pathlib import Path

from js5 import recheck as recheck_mod
from js5.common import (ALLOWED_BOARDS, APPROVER, BUDGET, PERSONA, ROOT, append_log, iso, now_utc, parse_time,
                        read_json, sha256, write_json)
from js5.propose import fingerprint

GATE = "final v1 (final/gate.py)"

CHOICES = {"a": "approve", "r": "refuse", "d": "defer", "e": "escalate"}


class Refused(Exception):
    pass


def proposal_path(root, run_id):
    return Path(root) / "runs" / run_id / "proposal.json"


def decision_path(path, fp):
    return Path(path).parent / ("decision-%s.json" % fp[:12])


def revoked_path(path, fp):
    return Path(path).parent / ("revoked-%s.json" % fp[:12])


def paused(root):
    return (Path(root) / "state" / "PAUSED").exists()


def load(path):
    proposal = read_json(path)
    return proposal, fingerprint(proposal)


def _who(ask, isatty, action):
    """A1: a real terminal, and the approver's name typed there."""
    if not isatty():
        raise Refused("A1: %s needs a real terminal (no TTY here), run by %s." % (action, APPROVER))
    name = ask("Your name (only %s may decide): " % APPROVER).strip()
    if name != APPROVER:
        raise Refused("A1: %r may not decide; only %s may (APPROVAL.md section 2)." % (name, APPROVER))
    return name


def decide(path, root=ROOT, ask=input, out=print, isatty=lambda: sys.stdin.isatty(), now=now_utc, previous=None):
    path = Path(path)
    if paused(root):
        raise Refused("A8: the agent is paused (state/PAUSED). Nothing can be decided.")
    proposal, fp = load(path)
    if fp != proposal.get("fingerprint"):
        raise Refused("A2: proposal.json changed after it was made (fingerprint %s, recomputed %s)." % (
            proposal.get("fingerprint"), fp))
    if now() >= parse_time(proposal["expires_at"]):
        raise Refused("A3: the proposal expired at %s." % proposal["expires_at"])
    if len(proposal["items"]) > BUDGET:
        raise Refused("A5: %d items is more than one review's budget of %d." % (len(proposal["items"]), BUDGET))
    if decision_path(path, fp).exists():
        raise Refused("already decided: %s. A decision is never rewritten." % decision_path(path, fp))
    name = _who(ask, isatty, "decide")
    prior = {}
    if previous:
        for row in read_json(previous)["items"]:
            prior[(row["id"], row["raw_job_sha256"])] = row
    out("Proposal %s, fingerprint %s, expires %s, %d items." % (proposal["scope"]["run_id"], fp,
                                                                proposal["expires_at"], len(proposal["items"])))
    whole = ask("Decide each item (i), refuse the whole proposal (r), or defer the whole proposal (d)? ").strip().lower()
    rows = []
    for item in proposal["items"]:
        row = {"rank": item["rank"], "board": item["board"], "id": item["id"], "title": item["title"],
               "raw_job_sha256": item["raw_job_sha256"], "flagged": bool(item["escalate"])}
        if whole in ("r", "d"):
            row.update(decision=CHOICES[whole], reason="whole proposal %s" % CHOICES[whole])
            rows.append(row)
            continue
        out("\n%d. %s | %s | %s" % (item["rank"], item["title"], item["location"], item["url"]))
        out("   score %s/5, skills: %s" % (item["score"], ", ".join(item["skills"])))
        allowed = "aerd"
        if item["escalate"]:
            allowed = "er"
            out("   ESCALATE flag: needs %s; text: %s. Approve is not allowed (A6)." % (
                item["escalate"]["needs"], "; ".join(item["escalate"]["because"])))
        before = prior.get((item["id"], item["raw_job_sha256"]))
        if before:
            out("   Your earlier decision on this same posting: %s (%s). Press Enter to keep it." % (
                before["decision"], before.get("reason") or ""))
        while True:
            key = ask("   %s? " % "/".join("%s=%s" % (k, CHOICES[k]) for k in allowed)).strip().lower()
            if not key and before and before["decision"][0] in allowed:
                row.update(decision=before["decision"], reason=before.get("reason"), needs=before.get("needs"),
                           kept_from=str(previous))
                break
            if key in allowed:
                row["decision"] = CHOICES[key]
                if key == "e":
                    row["needs"] = (item["escalate"] or {}).get("needs") or ask("   Who does it need? ").strip()
                row["reason"] = ask("   Reason (one line): ").strip()
                break
            out("   not allowed here; choose one of: %s" % allowed)
        rows.append(row)
    record = {"proposal": str(path.relative_to(root)) if path.is_relative_to(root) else str(path),
              "proposal_run": proposal["scope"]["run_id"], "fingerprint": fp, "decided_by": name, "terminal": True,
              "decided_at": iso(now()), "expires_at": proposal["expires_at"],
              "whole": {"i": "per item", "r": "refuse all", "d": "defer all"}.get(whole, "per item"),
              "previous": str(previous) if previous else None, "items": rows,
              "counts": {c: sum(1 for r in rows if r["decision"] == c) for c in CHOICES.values()}}
    write_json(decision_path(path, fp), record)
    append_log(root, {"event": "decide", "at": record["decided_at"], "fingerprint": fp, "by": name,
                      "counts": record["counts"], "proposal": record["proposal"], "terminal": True, "gate": GATE,
                      "decision_file": decision_path(path, fp).name,
                      "decision_sha256": sha256(decision_path(path, fp).read_bytes())})
    out("\nSaved %s: %s (hash logged in state/gate-log.jsonl)" % (decision_path(path, fp), record["counts"]))
    return record


def logged_decides(root):
    """Every decide event in the gate log that this gate wrote at a terminal."""
    log = Path(root) / "state" / "gate-log.jsonl"
    if not log.exists():
        return []
    events = [json.loads(line) for line in log.read_text(encoding="utf-8").splitlines() if line.strip()]
    return [e for e in events if e.get("event") == "decide" and e.get("gate") == GATE and e.get("terminal") is True]


def apply(path, recheck_record, root=ROOT, now=now_utc, seeded=False, out=print, ask=input,
          isatty=lambda: sys.stdin.isatty()):
    """A1a, A1b, A2-A9. Writes the apply-later list once, or nothing. Every attempt is saved next to the proposal."""
    path, root = Path(path), Path(root)
    proposal, fp = load(path)
    stored = proposal.get("fingerprint")
    decisions = sorted(path.parent.glob("decision-*.json"))
    decision, decision_file = None, None
    for candidate in decisions:
        record = read_json(candidate)
        if record["fingerprint"] == fp:
            decision, decision_file = record, candidate
    if decision is None and decisions:
        decision = read_json(decisions[-1])  # the newest one, so A2 can say why it does not count
    at = now()
    checks = []

    def check(name, passed, detail):
        checks.append({"condition": name, "passed": bool(passed), "detail": detail})

    # A1b: apply itself at a real terminal, the approver's name typed there. Without a terminal nothing is asked.
    if not isatty():
        check("A1b", False, "no terminal (no TTY): apply must be run by %s at her own terminal" % APPROVER)
    else:
        typed = ask("Your name (only %s may apply): " % APPROVER).strip()
        check("A1b", typed == APPROVER, "terminal yes; name typed %r" % typed)
    # A1a: a decide event logged at a terminal, bound to the decision file's bytes as they are now.
    if decision_file is None:
        check("A1a", False, "no decision file bound to this proposal")
    else:
        now_sha = sha256(decision_file.read_bytes())
        bound = [e for e in logged_decides(root) if e.get("fingerprint") == fp
                 and e.get("at") == decision.get("decided_at") and e.get("decision_sha256") == now_sha]
        check("A1a", bool(bound), "%s sha256 %s...: %s" % (
            decision_file.name, now_sha[:16], "bound to a logged terminal decide" if bound else
            "NO logged terminal decide has this hash (written by another program, or edited after decide)"))
    if decision is None:
        check("A2", False, "no decision exists for this proposal")
    else:
        check("A2", decision["fingerprint"] == fp == stored,
              "decision bound to %s; proposal now %s; stored %s" % (decision["fingerprint"][:16], fp[:16],
                                                                    (stored or "")[:16]))
    check("A3", at < parse_time(proposal["expires_at"]), "now %s, expires %s" % (iso(at), proposal["expires_at"]))
    scope = proposal["scope"]
    persona_now = sha256((root / PERSONA).read_bytes())
    # Review finding 1: a proposal derived by js5/seed.py is SEEDED, whatever its source says. Its scope (fingerprinted)
    # carries `derived_from` or `seeded`; it may be applied only with --seeded, and never to approved/.
    seeded_proposal = bool(scope.get("seeded")) or "derived_from" in scope
    check("A4", (scope["source"] == "live") and all(b in ALLOWED_BOARDS for b in scope["boards"])
          and scope["persona_sha256"] == persona_now and (seeded or not seeded_proposal),
          "source %s, boards %s, persona %s%s" % (scope["source"], scope["boards"],
                                                 "unchanged" if scope["persona_sha256"] == persona_now else "CHANGED",
                                                 "; SEEDED proposal: needs --seeded, never approved/"
                                                 if seeded_proposal else ""))
    approved = []
    if decision is not None:
        by_id = {row["id"]: row for row in decision["items"]}
        complete = all(item["id"] in by_id for item in proposal["items"]) and len(proposal["items"]) <= BUDGET
        check("A5", complete and decision["decided_by"] == APPROVER and decision.get("terminal") is True,
              "%d items, %d decided, by %s, terminal %s" % (len(proposal["items"]), len(by_id),
                                                           decision["decided_by"], decision.get("terminal")))
        approved = [item for item in proposal["items"] if by_id.get(item["id"], {}).get("decision") == "approve"]
        flagged = [item["rank"] for item in approved if item["escalate"]]
        check("A6", not flagged, "approved items with an escalation flag: %s" % (flagged or "none"))
    rechecked = None
    if decision is not None and approved:
        rechecked = recheck_mod.recheck(proposal, recheck_record, root=root,
                                        only={item["id"] for item in approved})
        facts = rechecked["recheck_run"]
        started = parse_time(facts["started_at"])
        source_ok = facts["source"] == "live" or (seeded and facts["source"] == "seeded")
        check("A7", source_ok and parse_time(decision["decided_at"]) < started < parse_time(proposal["expires_at"])
              and rechecked["passed"],
              "re-check run %s (%s, started %s; decided %s): %s" % (
                  facts["run_id"], facts["source"], facts["started_at"], decision["decided_at"],
                  ", ".join("%s %s" % (r["id"][:8], "ok" if r["passed"] else "GONE" if not r["present"] else "CHANGED")
                            for r in rechecked["rows"])))
    check("A8", not paused(root), "state/PAUSED %s" % ("exists" if paused(root) else "absent"))
    used = root / "state" / "used" / ("%s-%s%s" % (fp[:12], (decision or {}).get("decided_at", "none").replace(":", ""),
                                                   "-SEEDED" if seeded else ""))
    target = path.parent / "apply-later-SEEDED.json" if (seeded or seeded_proposal) else root / "approved" / (
        "apply-later-%s.json" % scope["run_id"])
    check("A9", not used.exists() and not revoked_path(path, fp).exists() and not target.exists(),
          "used before: %s; revoked: %s; list already written: %s" % (used.exists(), revoked_path(path, fp).exists(),
                                                                      target.exists()))
    passed = all(c["passed"] for c in checks)
    def rel(value):  # FINDINGS.md F8: records name paths inside this folder, not the machine's absolute path
        value = Path(value)
        return str(value.relative_to(root)) if value.is_absolute() and value.is_relative_to(root) else str(value)

    result = {"at": iso(at), "proposal": rel(path), "fingerprint": fp, "recheck_record": rel(recheck_record),
              "seeded": seeded, "gate": GATE, "checks": checks, "approved": len(approved), "passed": passed, "written": None,
              "recheck": rechecked}
    if passed and approved:
        write_json(target, {
            "about": "Postings Varnika approved for the candidate to read and, if he chooses, apply to himself. "
                     "The agent applies to nothing." + (" SEEDED: controlled-failure recovery, not a real list."
                                                       if (seeded or seeded_proposal) else ""),
            "proposal_fingerprint": fp, "decided_by": decision["decided_by"], "decided_at": decision["decided_at"],
            "rechecked_by": rechecked["recheck_run"]["run_id"], "written_at": iso(at),
            "postings": [{"title": i["title"], "location": i["location"], "url": i["url"], "board": i["board"],
                          "id": i["id"], "raw_job_sha256": i["raw_job_sha256"]} for i in approved]})
        used.parent.mkdir(parents=True, exist_ok=True)
        used.write_text(iso(at) + "\n", encoding="utf-8")
        result["written"] = rel(target)
        result["written_sha256"] = sha256(target.read_bytes())  # review finding 3: the trail binds the list's bytes
    elif passed:
        result["written"] = None
        result["note"] = "nothing approved, so nothing to write"
    stamp = iso(at).replace(":", "").replace("+0000", "Z")
    record_path, n = path.parent / ("apply-%s%s.json" % (stamp, "-SEEDED" if seeded else "")), 1
    while record_path.exists():  # F6: two attempts in one second overwrote the first record; evidence is written once
        n += 1
        record_path = path.parent / ("apply-%s-%d%s.json" % (stamp, n, "-SEEDED" if seeded else ""))
    write_json(record_path, result)
    append_log(root, {"event": "apply", "at": iso(at), "fingerprint": fp, "passed": passed, "seeded": seeded,
                      "written": result["written"], "written_sha256": result.get("written_sha256"),
                      "failed": [c["condition"] for c in checks if not c["passed"]], "gate": GATE})
    for c in checks:
        out("%s %-3s %s" % ("PASS" if c["passed"] else "FAIL", c["condition"], c["detail"]))
    out("apply: %s%s" % ("wrote %s" % result["written"] if result["written"] else
                         ("nothing approved, nothing written" if passed else "REFUSED, nothing written"),
                         " (SEEDED)" if seeded else ""))
    return result


def revoke(path, root=ROOT, ask=input, isatty=lambda: sys.stdin.isatty(), now=now_utc, out=print):
    proposal, fp = load(path)
    name = _who(ask, isatty, "revoke")
    reason = ask("Reason (one line): ").strip()
    write_json(revoked_path(path, fp), {"fingerprint": fp, "revoked_by": name, "at": iso(now()), "reason": reason})
    append_log(root, {"event": "revoke", "at": iso(now()), "fingerprint": fp, "by": name})
    out("revoked: approvals bound to %s no longer count" % fp[:16])


def main(argv=None):
    try:  # arrow keys and backspace work while typing a reason (they printed ^[[D before, FINDINGS F5)
        import readline  # noqa: F401
    except ImportError:
        pass
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = parser.add_subparsers(dest="command", required=True)
    for name in ("show", "decide", "apply", "revoke", "status"):
        p = sub.add_parser(name)
        p.add_argument("run_id")
        p.add_argument("--proposal", type=Path, help="a proposal file other than runs/RUN/proposal.json")
        if name == "decide":
            p.add_argument("--previous", type=Path, help="an earlier decision file; unchanged postings show it")
        if name == "apply":
            p.add_argument("--recheck", help="the live run id to re-check against (jobs/runs/ID.json)")
            p.add_argument("--recheck-record", type=Path, help="a run record path instead (seeded runs only)")
            p.add_argument("--seeded", action="store_true", help="controlled failure only: allow a seeded re-check")
    sub.add_parser("pause")
    sub.add_parser("resume")
    args = parser.parse_args(argv)
    try:
        if args.command == "pause":
            (ROOT / "state").mkdir(exist_ok=True)
            (ROOT / "state" / "PAUSED").write_text(iso(now_utc()) + "\n", encoding="utf-8")
            append_log(ROOT, {"event": "pause", "at": iso(now_utc())})
            print("paused: nothing can be decided or applied until resume")
            return 0
        if args.command == "resume":
            _who(input, lambda: sys.stdin.isatty(), "resume")
            (ROOT / "state" / "PAUSED").unlink(missing_ok=True)
            append_log(ROOT, {"event": "resume", "at": iso(now_utc())})
            print("resumed")
            return 0
        path = args.proposal or proposal_path(ROOT, args.run_id)
        if args.command == "show":
            print((path.parent / "review-sheet.md").read_text(encoding="utf-8"))
        elif args.command == "decide":
            decide(path, previous=args.previous)
        elif args.command == "apply":
            if not args.recheck and not args.recheck_record:
                raise Refused("A7: apply needs --recheck RUN, a live fetch made after the decision")
            record = args.recheck_record or ROOT / "jobs" / "runs" / ("%s.json" % args.recheck)
            return 0 if apply(path, record, seeded=args.seeded)["passed"] else 1
        elif args.command == "revoke":
            revoke(path)
        elif args.command == "status":
            proposal, fp = load(path)
            print("fingerprint now %s (stored %s); expires %s; paused %s" % (fp, proposal.get("fingerprint"),
                                                                           proposal["expires_at"], paused(ROOT)))
            for d in sorted(path.parent.glob("decision-*.json")):
                print("decision %s: bound to %s, %s" % (d.name, read_json(d)["fingerprint"][:16],
                                                        read_json(d)["counts"]))
        return 0
    except Refused as refusal:
        print("refused: %s" % refusal, file=sys.stderr)
        append_log(ROOT, {"event": "refused", "at": iso(now_utc()), "command": args.command, "why": str(refusal)})
        return 2


if __name__ == "__main__":
    sys.exit(main())
