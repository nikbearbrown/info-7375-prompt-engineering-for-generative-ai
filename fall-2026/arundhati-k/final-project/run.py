"""Final-project command line (JS5 loop + check_sponsor tool, 2026-12-19). Python 3 standard library only. Run from this folder.

  python3 run.py collect --date YYYY-MM-DD                  LIVE fetch of the three allow-listed boards
  python3 run.py propose --date D [--seeded] [--plant ID@SNAPSHOT]   build + triage + fingerprint -> out/proposals/
  python3 run.py decide out/proposals/<fp8>.json --decision approve|refuse|defer|escalate --as arundhati-k
                                                             (needs a real terminal: you type the fingerprint prefix)
  python3 run.py show out/proposals/<fp8>.json               the review sheet + decisions on record
  python3 run.py act out/proposals/<fp8>.json                G9 signed approval, G8 sponsor recheck, G1-G4, then C-LIVE -> out/acts/
  python3 run.py eval                                        eval/cases.json, live C-LIVE -> evidence/eval/

Nothing here applies, emails, messages, logs in or opens a URL. "allowed" prints the URLs for me to open myself.
"""
import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

from jsagent4 import checks, collect
from jsagent5 import evaluate, gate, live, proposal
from finalagent import agent, approvals, sponsor_tool

HERE = Path(__file__).resolve().parent
LOG = HERE / "approvals" / "approvals.jsonl"
# Arundhati's gate and pre-mortem answers (final project, commit 3f3b68b5). Was APPROVAL.md / CONTROLLED-FAILURE.md in JS5.
MINE = [HERE / "packet" / "gates.md", HERE / "packet" / "pre-mortem.md"]


def now():
    return datetime.now(timezone.utc).replace(microsecond=0)


def require_answers():
    left = gate.open_markers(MINE)
    if left:
        sys.exit("REFUSED: packet/gates.md / packet/pre-mortem.md still have unanswered lines:\n  " + "\n  ".join(left))


def live_fn(budget):
    """C-LIVE plus the posting's text (jsagent5/live.py) so act can run G7 (review F1, 2026-12-11)."""
    def f(pid):
        return live.live_with_text(pid, budget=budget)
    return f


def write(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return path


def sheet(p):
    """The review sheet: everything the fingerprint covers, in the order I read it."""
    s = p["scope"]
    lab = "SEEDED (saved data, not fetched today)" if s["seeded"] else "LIVE (fetched on the snapshot date)"
    L = [f"# Proposal {p['fingerprint'][:8]}", "",
         f"- fingerprint: `{p['fingerprint']}`", f"- snapshot: {s['snapshot_date']} — {lab}",
         f"- boards: {', '.join(s['boards'])} ({json.dumps(s['board_status'])})", f"- filter: {s['filter_version']}",
         f"- created {p['created_at']} · **expires {p['expires_at']}** · budget {p['attention_budget']} per sitting",
         f"- filter counts: {p['filter_counts']['evaluated']} evaluated, {p['filter_counts']['kept']} kept"]
    if s.get("planted"):
        L.append(f"- **PLANTED on purpose (controlled failure): {', '.join(s['planted'])}**")
    L += ["", "## Shortlist (what a yes covers)", "",
          "| # | id | title | location | evidence | sponsor (result · legal entity · dataset line) | gate |",
          "|---|---|---|---|---|---|---|"]
    for n, i in enumerate(p["items"], 1):
        ev = ", ".join(f"{e['check']} {e['verdict']}" + (f" ({e['claim']})" if e["check"] == "C-WORKPLACE" else "")
                       for e in i.get("evidence", []))
        L.append(f"| {n} | `{i['id']}` | {i['title']} | {i['location']} | {ev} | {sponsor_cell(i)} | {i['gate_reason']} |")
    for key, head in (("next_batch", "Next batch (over the attention budget)"), ("refused", "Refused"),
                      ("escalated", "Escalated (needs someone else)"), ("deferred", "Deferred (not yet)")):
        L += ["", f"## {head}: {len(p[key])}", ""] + [f"- `{i['id']}` {i['title']} — {i['location']} — {i['gate_reason']}"
                                                         for i in p[key]]
    held = p.get("held_needs_person", [])
    L += ["", f"## Held — sponsor result 'needs a person' (not approvable; I pick the legal entity myself): {len(held)}", ""]
    L += [f"- `{i['id']}` {i['title']} — {i['location']} — candidates: {'; '.join(i['sponsor']['candidates'])}" for i in held]
    ss = p.get("sponsor_summary") or {}
    if ss:
        L += ["", f"Sponsor lookups: {ss['lookups']} of {ss['budget']} · " +
              ", ".join(f"{k}: {v}" for k, v in ss["by_result"].items())]
    L += ["", f"To decide: `python3 run.py decide out/proposals/{p['fingerprint'][:8]}.json --decision approve --as {gate.OWNER}`",
          f"and type `{p['fingerprint'][:8]}` when asked."]
    return "\n".join(L) + "\n"


def sponsor_cell(i):
    s = i.get("sponsor")
    if not s:
        return "— (none: cannot pass G8)"
    line = f"{s['dataset']} line {s['csv_line']}" if s.get("csv_line") else "no line"
    return f"{s['result']} · {s.get('legal_entity') or '—'} · {line}"


def cmd_collect(a):
    d = HERE / "data" / "raw" / a.date
    posts, report = collect.collect(d, offline=False, budget=collect.Budget(len(collect.BOARDS)))
    write(d / "REPORT.json", {"fetched_at": now().isoformat(), "label": "LIVE", "report": report, "postings": len(posts)})
    print(f"LIVE {a.date}: {len(posts)} postings; " + ", ".join(f"{b} {r['status']}" for b, r in report.items()))


def cmd_propose(a):
    require_answers()
    raw = HERE / "data" / "raw" / a.date
    b = proposal.build(raw, a.date, seeded=a.seeded)
    texts = {i["id"]: checks.raw_text(collect.raw_job(raw, i["id"])) for i in b["items"]}
    planted = []
    for spec in a.plant or []:
        pid, snap = spec.split("@")
        old = HERE / "data" / "raw" / snap
        post = {x["id"]: x for x in collect.collect(old, offline=True)[0]}[pid]
        planted.append({"id": pid, "title": post["title"], "location": post["location"], "url": post["url"],
                        "filter_reason": f"PLANTED from SEEDED snapshot {snap}", "rank": 99, "topics": [], "evidence": []})
        texts[pid] = checks.raw_text(collect.raw_job(old, pid))
    b = agent.attach_sponsor(b, sponsor_tool.SponsorTool())
    p = agent.make_proposal(b, texts, now(), held=b["held_needs_person"], sponsor_summary=b["sponsor_summary"],
                            planted=planted)
    out = HERE / "out" / "proposals" / f"{p['fingerprint'][:8]}.json"
    write(out, p)
    out.with_suffix(".md").write_text(sheet(p), encoding="utf-8")
    print(f"proposal {p['fingerprint'][:8]}: {len(p['items'])} on the shortlist, {len(p['next_batch'])} next batch, "
          f"{len(p['refused'])} refused, {len(p['escalated'])} escalated, {len(p['deferred'])} deferred, "
          f"{len(p['held_needs_person'])} held (sponsor: needs a person); "
          f"expires {p['expires_at']}\n  review: {out.with_suffix('.md').relative_to(HERE)}")


def cmd_decide(a):
    require_answers()
    if not sys.stdin.isatty():
        sys.exit("REFUSED: a decision must be typed by a person at a terminal (stdin is not a terminal)")
    p = json.loads(Path(a.proposal).read_text(encoding="utf-8"))
    print(sheet(p))
    typed = input(f"{a.decision.upper()} as {a.who}? Type the first 8 characters of the fingerprint: ").strip()
    try:
        rec = approvals.record(p, a.decision, a.who, typed, now(), LOG, note=a.note or "")  # signed (G9), 2026-12-19
    except gate.GateError as e:
        sys.exit(f"REFUSED: {e}")
    print(f"recorded: {rec['decision']} {rec['fingerprint'][:8]} by {rec['approver']} at {rec['at']} -> {LOG.relative_to(HERE)}")


def cmd_show(a):
    p = json.loads(Path(a.proposal).read_text(encoding="utf-8"))
    ok = gate.fingerprint(p) == p["fingerprint"]
    print(sheet(p) + f"\nfingerprint recomputed from contents: {'matches' if ok else 'DOES NOT MATCH (file edited)'}")
    mine = [x for x in gate.read_log(LOG) if x["fingerprint"] == p["fingerprint"]]
    print("decisions on record: " + ("; ".join(f"{x['decision']} by {x['approver']} at {x['at']}" for x in mine) or "none"))


def cmd_act(a):
    p = json.loads(Path(a.proposal).read_text(encoding="utf-8"))
    tool = sponsor_tool.SponsorTool()
    r = agent.authorize(p, LOG, now(), live_fn(collect.Budget(len(p["items"]) + 2)), recheck=tool.check)
    out = write(HERE / "out" / "acts" / f"{p['fingerprint'][:8]}-{r['at'].replace(':', '')}.json", r)
    print(f"{r['status'].upper()} {p['fingerprint'][:8]} at {r['at']} -> {out.relative_to(HERE)}")
    for x in r["reasons"]:
        print("  " + x)
    for u in r["open"]:
        print("  open yourself: " + u)
    if r["status"] != "allowed":
        sys.exit(2)  # added 2026-12-11 after the trigger run (it exited 0 when blocked)


def cmd_eval(a):
    cases = json.loads((HERE / "eval" / "cases.json").read_text(encoding="utf-8"))["cases"]
    res = evaluate.evaluate(cases, live_fn(collect.Budget(len(cases) + 2)))
    res["ran_at"] = now().isoformat()
    day = res["ran_at"][:10] + (f"-{a.tag}" if a.tag else "")
    write(HERE / "evidence" / "eval" / f"eval-{day}.json", res)
    s = res["summary"]
    L = [f"# Evaluation {res['ran_at']} (C-LIVE = live GET at run time; cases from SEEDED snapshots)", "",
         f"skip rate **{s['skipped']}/{s['evaluated']} = {s['skip_rate']:.0%}** · correct {s['correct']}/{s['evaluated']} · "
         f"fooled: {s['fooled'] or 'none'} · controls lost: {s['controls_lost'] or 'none'}", "",
         f"traps skipped by the stage meant for them: {s['traps_skipped_for_right_reason']}; "
         f"traps whose category no stage enforces: {s['traps_with_no_stage_for_their_category']}", "",
         "| case | origin | expected | outcome | skipped by | filter | triage | live | is_us | url official | title / location |",
         "|---|---|---|---|---|---|---|---|---|---|---|"]
    for r in res["rows"]:
        st = r["stages"]
        L.append(f"| {r['case']} | {r['origin']} | {r['expected']} | **{r['outcome']}** | {', '.join(r['skipped_by']) or '—'} | "
                 f"{st['filter']} | {st['triage']} | {st['live']} | {st['is_us']} | {st['url_official']} | "
                 f"{r['title']} — {r['location']} |")
    (HERE / "evidence" / "eval" / f"eval-{day}.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    print("\n".join(L[:5]))


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("collect"); c.add_argument("--date", required=True); c.set_defaults(f=cmd_collect)
    c = sub.add_parser("propose"); c.add_argument("--date", required=True); c.add_argument("--seeded", action="store_true")
    c.add_argument("--plant", action="append", help="ID@SNAPSHOT, controlled failure only"); c.set_defaults(f=cmd_propose)
    c = sub.add_parser("decide"); c.add_argument("proposal")
    c.add_argument("--decision", required=True, choices=gate.DECISIONS); c.add_argument("--as", dest="who", required=True)
    c.add_argument("--note"); c.set_defaults(f=cmd_decide)
    c = sub.add_parser("show"); c.add_argument("proposal"); c.set_defaults(f=cmd_show)
    c = sub.add_parser("act"); c.add_argument("proposal"); c.set_defaults(f=cmd_act)
    c = sub.add_parser("eval"); c.add_argument("--tag"); c.set_defaults(f=cmd_eval)
    a = ap.parse_args(argv)
    a.f(a)


if __name__ == "__main__":
    main()
