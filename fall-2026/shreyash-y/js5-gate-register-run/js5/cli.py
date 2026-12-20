"""python3 -m js5 <command>. Claude Code's design.

Commands the agent (or Claude Code) may run:
  propose --run RUN        build the proposal for a JS4 run (fresh own-page lookups), freeze it, write
                           gate/review/<run>-<fp12>.md and its queue
  check --proposal FP      the gate's reading of a frozen proposal now (logged; writes nothing else)
  act --decision ID        act on a recorded decision at the effect boundary (asks each own page again)
  contest --key K ...      record that a posting is contested; it is held until Shreyash closes it
  evalset [--write]        run the evaluation set before and after the stage checks
  cleanup [--apply]        the retention plan (a dry run unless --apply)
  verify                   problems with the gate's own records
  status                   pause, decisions, contests, tracker

Commands only a person may run. Each refuses to start without an interactive terminal, so Claude Code,
which has none, cannot run them. This is a speed bump, not authentication: the name is typed, not
verified (APPROVAL.md section 4):
  decide --proposal FP     record a decision on a frozen proposal
  revoke --decision ID     revoke a decision
  pause / resume           stop or restart the agent
  close-contest --key K    close a contest after reviewing it"""
import argparse
import datetime as dt
import json
import os
import pathlib
import sys
import time

ROOT = pathlib.Path(__file__).resolve().parent.parent
PERSON_ONLY = {"decide", "revoke", "pause", "resume", "close-contest"}


def _now():
    return dt.datetime.now(dt.timezone.utc).replace(microsecond=0)


def _state():
    from js5 import state
    return state.State(ROOT)


def _need_terminal(cmd):
    if not (os.isatty(0) and os.isatty(1)):
        print(f"{cmd} needs an interactive terminal: a person types it by hand. Claude Code and other tools have "
              "no terminal, so they cannot run it.", file=sys.stderr)
        return False
    return True


def _ask(prompt):
    return input(prompt).strip()


def _find_frozen(st, fp_prefix):
    matches = [p for p in st.proposals_dir.glob("*.json") if p.stem.startswith(fp_prefix)]
    if len(matches) != 1:
        return None, None
    return matches[0].stem, json.loads(matches[0].read_text())


def cmd_propose(args):
    from js4 import lookup
    from js5 import proposal
    st = _state()
    reg = st.register
    boards = [b.get("token") or b.get("board") or b.get("name") for b in json.loads((ROOT / "boards.json").read_text())
              .get("boards", [])]
    prop, queue = proposal.build_from_run(ROOT, args.run, _now(), lookup.Live(), reg, boards, "filter-v1.1.json",
                                          "persona/alex_morgan.json")
    fp = st.freeze(prop)
    review = ROOT / "gate" / "review"
    review.mkdir(parents=True, exist_ok=True)
    (review / f"{args.run}-{fp[:12]}-queue.json").write_text(json.dumps(queue, indent=2, ensure_ascii=False) + "\n")
    (review / f"{args.run}-{fp[:12]}.md").write_text(proposal.render_markdown(prop, queue, fp))
    st.audit("proposed", at=_now(), fingerprint=fp, run_id=args.run, counts=queue["counts"])
    print(json.dumps({"fingerprint": fp, "items": len(prop["items"]), "expires_at": prop["expires_at"],
                      "counts": queue["counts"], "review": f"gate/review/{args.run}-{fp[:12]}.md"}, indent=2))
    return 0


def cmd_decide(args):
    from js5 import gate, proposal
    st = _state()
    reg = st.register
    fp, prop = _find_frozen(st, args.proposal)
    if prop is None:
        print(f"no single frozen proposal starts with {args.proposal!r}", file=sys.stderr)
        return 2
    now = _now()
    if now >= gate.parse_time(prop["expires_at"]):
        print(f"This proposal expired at {prop['expires_at']}; a decision on it cannot count (case 14). Nothing was "
              f"recorded. Rebuild it from fresh pages: python3 -m js5 propose --run {prop['scope']['run_id']}")
        return 3
    print(proposal.render_markdown(prop, {"counts": {"offered": len(prop["items"])}, "queue": []}, fp))
    print("The postings not offered, with reasons, are in gate/review/.\n")
    print(f"PROPOSAL FINGERPRINT: {fp}\n(the posting_sha256 lines above identify single postings; they are not it)\n")
    typed = _ask("Your full name: ")
    # Claude Code's change after Shreyash's first try (2026-12-13): letter case and spacing do not count,
    # and the record always holds the register's spelling. The gate itself still requires that spelling.
    name = next((a for a in reg["approvers"] if " ".join(typed.split()).casefold() == a.casefold()), typed)
    if gate.non_human(name, reg) or name not in reg["approvers"]:
        print(f"{typed!r} may not decide; only {', '.join(reg['approvers'])} may. Nothing was recorded.")
        return 3
    value = _ask("Your decision (approve, refuse, defer or escalate): ")
    if value not in gate.VALUES:
        print(f"{value!r} is not one of approve, refuse, defer, escalate. Nothing was recorded.")
        return 3
    if _ask("Type the first 12 characters of the PROPOSAL FINGERPRINT printed above: ").strip() != fp[:12]:
        print(f"That is not the start of this proposal's fingerprint ({fp[:12]}...). Nothing was recorded.")
        return 3
    reason = _ask("Your reason, in your own words (one line): ")
    now = _now()
    if now >= gate.parse_time(prop["expires_at"]):
        print(f"The proposal expired at {prop['expires_at']} while you were deciding. Nothing was recorded.")
        return 3
    rec = gate.new_decision(prop, decision=value, approver=name, decided_at=now, reason=reason,
                            how_given="typed by hand in an interactive terminal: python3 -m js5 decide", register=reg)
    st.append_decision(rec)
    v = gate.evaluate(prop, rec, now, st)
    print(f"\nRecorded decision {rec['decision_id']} ({value}) at {rec['decided_at']}; it expires at {rec['expires_at']}.")
    print(f"The gate's reading now: {v.status}: {'; '.join(v.reasons)}")
    if value == "approve":
        print(f"Nothing has been written yet. The tracker is written by: python3 -m js5 act --decision {rec['decision_id']}")
    return 0


def cmd_check(args):
    """The gate's reading of a frozen proposal now, with no decision or with a recorded one. Logged."""
    from js5 import gate
    st = _state()
    fp, prop = _find_frozen(st, args.proposal)
    if prop is None:
        print(f"no single frozen proposal starts with {args.proposal!r}", file=sys.stderr)
        return 2
    rec = st.find_decision(args.decision) if args.decision else None
    now = _now()
    v = gate.evaluate(prop, rec, now, st)
    st.audit("check", at=now, fingerprint=fp, decision_id=args.decision, status=v.status, reasons=v.reasons)
    print(json.dumps({"checked_at": gate.iso(now), "fingerprint": fp, "built_at": prop["built_at"],
                      "expires_at": prop["expires_at"], "decision": args.decision, "status": v.status,
                      "reasons": v.reasons}, indent=2))
    return 0


def cmd_act(args):
    from js4 import lookup
    from js5 import gate
    st = _state()
    rec = st.find_decision(args.decision)
    if rec is None:
        print(f"no decision {args.decision} is recorded", file=sys.stderr)
        return 2
    prop = json.loads(pathlib.Path(args.proposal).read_text()) if args.proposal else st.frozen(rec["fingerprint"])
    if prop is None:
        print("the proposal this decision names is not frozen", file=sys.stderr)
        return 2
    if args.barrier:
        barrier = pathlib.Path(args.barrier)
        barrier.mkdir(parents=True, exist_ok=True)
        (barrier / f"ready-{os.getpid()}").write_text(str(os.getpid()))
        start = time.monotonic()
        while len(list(barrier.glob("ready-*"))) < args.copies:
            if time.monotonic() - start > 60:
                print(json.dumps({"pid": os.getpid(), "status": "barrier timed out; did nothing"}))
                return 3
            time.sleep(0.002)
    v = gate.act_at_boundary(prop, rec, _now(), st, lookup.Live())
    print(json.dumps({"pid": os.getpid(), "status": v.status, "reasons": v.reasons, "changed": v.changed,
                      "serious": v.serious}, indent=2, ensure_ascii=False))
    return 0 if v.status == gate.APPROVED else 1


def cmd_revoke(args):
    st = _state()
    name = _ask("Your full name: ")
    reason = _ask("Why you are revoking it: ")
    st.revoke(args.decision, by=name, now=_now(), reason=reason)
    print(f"Revoked {args.decision}.")
    return 0


def cmd_pause(args):
    st = _state()
    name = _ask("Your full name: ")
    reason = _ask("Why you are pausing the agent: ")
    st.pause(by=name, now=_now(), reason=reason)
    print("The agent is paused. Every yes given before now is ended (A4).")
    return 0


def cmd_resume(args):
    st = _state()
    p = st.pause_record()
    if p is None:
        print("The agent is not paused.")
        return 0
    print(json.dumps(p, indent=2))
    problems = st.verify()
    if problems:
        print("Problems the agent still sees in its records:\n  " + "\n  ".join(problems))
    name = _ask("Your full name: ")
    note = _ask("What you reviewed and why it may resume: ")
    st.resume(by=name, now=_now(), note=note)
    print("Resumed. Decisions made before the pause stay ended; a new proposal needs a new decision.")
    return 0


def cmd_contest(args):
    st = _state()
    st.add_contest(args.key, what=args.what, received_from=args.received_from, now=_now())
    print(f"{args.key} is contested and held until Shreyash closes the contest.")
    return 0


def cmd_close_contest(args):
    st = _state()
    name = _ask("Your full name: ")
    outcome = _ask("What you checked and what you changed: ")
    st.close_contest(args.key, by=name, now=_now(), outcome=outcome)
    print(f"Closed the contest on {args.key}.")
    return 0


def cmd_evalset(args):
    from js5 import evalset
    before, after = evalset.run(stage_checks=False), evalset.run(stage_checks=True)
    text = evalset.report(before, after)
    print(text)
    if args.write:
        out = ROOT / "evidence" / "js5"
        out.mkdir(parents=True, exist_ok=True)
        stamp = _now().strftime("%Y%m%dT%H%M%SZ")
        (out / f"evalset-{stamp}.json").write_text(json.dumps({"ran_at": stamp, "before": before, "after": after},
                                                               indent=2, ensure_ascii=False) + "\n")
        (out / f"evalset-{stamp}.md").write_text(f"# Evaluation set, run {stamp}\n\n" + text)
        print(f"wrote evidence/js5/evalset-{stamp}.md and .json")
    return 0


def cmd_cleanup(args):
    from js5 import retention
    st = _state()
    plan = retention.plan(ROOT, st.register, dt.date.today(), transcripts_dir=args.transcripts)
    print(json.dumps(plan, indent=2))
    if args.apply:
        deleted = retention.apply(ROOT, plan)
        st.audit("cleanup", at=_now(), deleted=deleted, by_hand=[x["path"] for x in plan["by_hand"]])
        print(f"deleted {len(deleted)} file(s)")
    return 0


def cmd_verify(args):
    problems = _state().verify()
    print("\n".join(problems) if problems else "no problems found in the gate's records")
    return 1 if problems else 0


def cmd_status(args):
    st = _state()
    print(json.dumps({"paused": st.pause_record(), "decisions": [
        {k: d.get(k) for k in ("decision_id", "decision", "approver", "decided_at", "expires_at", "fingerprint")}
        for d in st.decisions()], "revoked": [d["decision_id"] for d in st.decisions() if st.revoked(d["decision_id"])],
        "used": [d["decision_id"] for d in st.decisions() if st.used(d["decision_id"])],
        "open_contests": st.open_contests(), "tracker_rows": len(st.tracker_entries())}, indent=2))
    return 0


def main(argv):
    ap = argparse.ArgumentParser(prog="python3 -m js5")
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("propose"); p.add_argument("--run", required=True)
    p = sub.add_parser("decide"); p.add_argument("--proposal", required=True)
    p = sub.add_parser("check"); p.add_argument("--proposal", required=True); p.add_argument("--decision")
    p = sub.add_parser("act"); p.add_argument("--decision", required=True); p.add_argument("--proposal")
    p.add_argument("--barrier"); p.add_argument("--copies", type=int, default=2)
    p = sub.add_parser("revoke"); p.add_argument("--decision", required=True)
    sub.add_parser("pause"); sub.add_parser("resume")
    p = sub.add_parser("contest"); p.add_argument("--key", required=True); p.add_argument("--what", required=True)
    p.add_argument("--from", dest="received_from", required=True)
    p = sub.add_parser("close-contest"); p.add_argument("--key", required=True)
    p = sub.add_parser("evalset"); p.add_argument("--write", action="store_true")
    p = sub.add_parser("cleanup"); p.add_argument("--apply", action="store_true"); p.add_argument("--transcripts")
    sub.add_parser("verify"); sub.add_parser("status")
    if argv and argv[0] in PERSON_ONLY and not _need_terminal(argv[0]):
        return 2
    args = ap.parse_args(argv)
    return {"propose": cmd_propose, "decide": cmd_decide, "check": cmd_check, "act": cmd_act, "revoke": cmd_revoke, "pause": cmd_pause,
            "resume": cmd_resume, "contest": cmd_contest, "close-contest": cmd_close_contest, "evalset": cmd_evalset,
            "cleanup": cmd_cleanup, "verify": cmd_verify, "status": cmd_status}[args.cmd](args)
