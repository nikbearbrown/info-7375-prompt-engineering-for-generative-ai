"""Job-Search Agent 4, from this folder:

  python3 -m js4 init                                   create notes v0 in runs/memory/ (once)
  python3 -m js4 check-plan [--seeded MAP]              P0 only: prints plan-check.json
  python3 -m js4 run [--seeded MAP] [--barrier]         one run: P0, watchers A and B as two processes, P9, P10
  python3 -m js4 notes verify|show N|diff A B [--memory DIR]
  python3 -m js4 edge runs/<run> E2..E9 --watcher A|B
  python3 -m js4 check-report runs/<run> [--report-json F --report-md F]
  python3 -m js4 plant runs/<run>                       the planted-error copies (evidence/planted/)
  python3 -m js4 premortem T2|T3                        the premortem's triggers on a scratch copy of the notes
  python3 -m js4 demo-injection                         a planted posting with instruction text (PLANTED, SEEDED)

Run every command from this folder. Exit codes: 0 finished, 2 incomplete or deferred, 3 budget
exhausted, 4 halted (error)."""
import argparse
import datetime
import json
import os
import pathlib
import shutil
import subprocess
import sys

from jsagent import policy
from js4 import check_report, edges, plan, report, store

HERE = pathlib.Path(__file__).resolve().parent.parent
EXIT = {"finished": 0, "incomplete": 2, "budget-exhausted": 3, "error": 4}


def stamp():
    return datetime.datetime.now(datetime.timezone.utc).strftime("%Y%m%dT%H%M%SZ")


def jdump(o):
    return (json.dumps(o, indent=1, ensure_ascii=False) + "\n").encode()


def mem_store(memory):
    return store.Store(HERE / memory, runs_root=HERE / "runs")


def cmd_init(a):
    mem_store(a.memory).init(run=f"init-{stamp()}")
    print(f"created {a.memory}/notes-v0000.json")
    return 0


def cmd_check_plan(a):
    pc = plan.check_plan(HERE, "SEEDED" if a.seeded else "LIVE", a.seeded, a.memory)
    print(json.dumps(pc, indent=1))
    return 0 if pc["ok"] else 4


def run(mode, replay=None, barrier=False, watchers=None, memory="runs/memory", run_id=None, wrong_version=None,
        barrier_dir=None, barrier_count=None, quiet=False):
    p = plan.parse((HERE / "PLAN.md").read_text())
    watchers = watchers or list(p["watchers"])
    run_id = run_id or f"{stamp()}-{mode}"
    run_dir = HERE / "runs" / run_id
    files = policy.Files(HERE, HERE / "runs")
    pc = plan.check_plan(HERE, mode, replay, memory)
    files.write(run_dir / "plan-check.json", jdump(pc))
    if not pc["ok"]:
        print(f"run {run_id}: halted in P0 check-plan:\n  " + "\n  ".join(pc["problems"]))
        return 4, run_dir
    if barrier and barrier_dir is None:
        barrier_dir = run_dir / "barrier"
        barrier_dir.mkdir(parents=True)
    cmds = []
    for w in watchers:
        c = [sys.executable, "-m", "js4.watcher", "--run", run_id, "--watcher", w, "--mode", mode, "--memory", memory]
        if replay:
            c += ["--replay", replay]
        if barrier_dir:
            c += ["--barrier", str(barrier_dir), "--barrier-count", str(barrier_count or len(watchers))]
        if wrong_version:
            c += ["--wrong-version", wrong_version]
        cmds.append((w, c))
    procs = [(w, subprocess.Popen(c, cwd=HERE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)) for w, c in cmds]
    limit = max(p["watchers"][w]["budget"]["max_watcher_seconds"] for w in watchers) + 30
    for w, pr in procs:
        try:
            out, err = pr.communicate(timeout=limit)
        except subprocess.TimeoutExpired:
            pr.kill()
            out, err = pr.communicate()
            if not (run_dir / w / "ended.json").exists():
                files.write(run_dir / w / "ended.json", jdump({"watcher": w, "run": run_id, "mode": mode, "state": "stopped",
                                                               "kind": "defer", "reason": f"killed after {limit} s"}))
        files.write(run_dir / f"{w}-stderr.txt", err.encode())
    rep = report.build(run_dir, HERE)
    files.write(run_dir / "report.json", jdump(rep))
    files.write(run_dir / "report.md", report.render(rep).encode())
    findings = check_report.check(run_dir, HERE)
    files.write(run_dir / "check-report.json", jdump({"status": "FAILED CHECK" if findings else "passed",
                                                       "findings": findings}))
    if not quiet:
        print(f"run {run_id} ({mode}): exit {rep['exit']}; notes final v{rep['notes']['final']:04d}; "
              f"check-report {'FAILED CHECK' if findings else 'passed'}")
        for w, v in rep["watchers"].items():
            print(f"  watcher {w}: {v['state']}" + (f" ({v['reason']})" if v.get("reason") else "")
                  + (f", wrote v{v['version']:04d}" if v.get("version") is not None else "") + f", loop exit {v['loop_exit']}")
        for b in rep["boards"]:
            print(f"  {b['board']:<26} {b['watcher']} {b['status']:<8} fetched {b['fetched']}  new {b['new']}  "
                  f"not listed {b['not_listed']}  gone {b['gone']}  returned {b['returned']}")
        print(f"  kept postings: {len(rep['kept'])}; fresh-is-not-true cases: {len(rep['fresh_is_not_true'])}; "
              f"flagged texts: {len(rep['flags'])}")
        for f in findings:
            print("  CHECK:", f)
        print(f"  report: runs/{run_id}/report.md")
    return (4 if findings else EXIT[rep["exit"]]), run_dir


def cmd_run(a):
    code, _ = run("SEEDED" if a.seeded else "LIVE", a.seeded, a.barrier, a.watchers.split(",") if a.watchers else None,
                  a.memory, a.run_id)
    return code


def cmd_notes(a):
    s = mem_store(a.memory)
    if a.what == "verify":
        problems = s.verify()
        print(f"{len(s.versions())} versions in {a.memory}: " + ("chain and labels OK" if not problems else "PROBLEMS"))
        for p in problems:
            print("  " + p)
        return 0 if not problems else 4
    if a.what == "show":
        n = int(a.args[0])
        notes, sha = s.load(n)
        print(json.dumps({k: notes[k] for k in ("version", "parent_version", "parent_sha256", "writer", "run", "mode",
                                                 "written_at")}, indent=1))
        print(f"sha256 {sha}; {len(notes['postings'])} postings, {len(notes['boards'])} boards, {len(notes['sources'])} sources")
        return 0
    if a.what == "diff":
        print(diff_md(s, int(a.args[0]), int(a.args[1])))
        return 0


def diff_md(s, a, b):
    A, _ = s.load(a)
    B, _ = s.load(b)
    out = [f"# Notes diff v{a:04d} -> v{b:04d}", ""]
    for n in range(a + 1, b + 1):
        v, sha = s.load(n)
        out.append(f"- v{n:04d}: writer {v['writer']}, run {v['run']}, mode {v['mode']}, written_at {v['written_at']}, "
                   f"parent v{v['parent_version']:04d}, {len(v['changed'])} facts changed")
    out.append("")
    for token in sorted(set(A["boards"]) | set(B["boards"])):
        ka = {k for k, r in A["postings"].items() if r["board"] == token}
        kb = {k for k, r in B["postings"].items() if r["board"] == token}
        st = lambda N, k: N["postings"][k]["status"]["value"] if k in N["postings"] else "absent"
        changed = sorted(k for k in ka & kb if st(A, k) != st(B, k))
        ba, bb = A["boards"].get(token, {}), B["boards"].get(token, {})
        out.append(f"## {token}: board {ba.get('status', 'absent')} -> {bb.get('status', 'absent')}; "
                   f"postings {len(ka)} -> {len(kb)}; added {len(kb - ka)}; status changed {len(changed)}")
        lab = B["sources"].get(bb.get("source"), {}) if bb else {}
        if lab:
            out.append(f"  source of v{b:04d}'s board fact: {lab.get('url')} observed_at {lab.get('observed_at')} "
                       f"({lab.get('mode')}{', replays ' + lab['replays'] if lab.get('replays') else ''}), sha256 {lab.get('sha256', '')[:16]}…")
        for k in changed[:25]:
            sa, sb = A["postings"][k]["status"], B["postings"][k]["status"]
            src = B["sources"].get(sb["source"], {})
            out.append(f"  - {k} {json.dumps(B['postings'][k]['title']['value'], ensure_ascii=False)}: {sa['value']} -> {sb['value']} "
                       f"({sb.get('reason', '')}; source {src.get('kind')} {src.get('url')} at {src.get('observed_at')})")
        if len(changed) > 25:
            out.append(f"  - … and {len(changed) - 25} more")
        for k in sorted(kb - ka)[:5]:
            r = B["postings"][k]
            out.append(f"  + {k} {json.dumps(r['title']['value'], ensure_ascii=False)} first seen {r['first_seen']['observed_at']}")
        if len(kb - ka) > 5:
            out.append(f"  + … and {len(kb - ka) - 5} more")
    return "\n".join(out) + "\n"


def cmd_edge(a):
    run_dir = (HERE / a.run_dir).resolve()
    problems = edges.ALL[a.edge](run_dir, a.watcher, HERE)
    print(f"{a.edge} for watcher {a.watcher} in {run_dir.name}: " + ("holds" if not problems else "FAILS"))
    for p in problems:
        print("  " + p)
    return 0 if not problems else 1


def cmd_check_report(a):
    findings = check_report.check(HERE / a.run_dir, HERE, a.report_json and HERE / a.report_json,
                                  a.report_md and HERE / a.report_md)
    print(("FAILED CHECK: " if findings else "check-report passed: ") + f"{len(findings)} findings")
    for f in findings:
        print("  " + f)
    return 1 if findings else 0


def cmd_plant(a):
    """Two planted copies of a real report: one number changed in report.json, the same number changed
    in report.md (the "42 in the trace, 99 in the claim" case, PLAN.md E10)."""
    run_dir = HERE / a.run_dir
    rep = json.loads((run_dir / "report.json").read_text())
    md = (run_dir / "report.md").read_text()
    b = next(x for x in rep["boards"] if isinstance(x.get("fetched"), int) and x["fetched"] > 0)
    true, planted = b["fetched"], 99 if b["fetched"] != 99 else 98
    # Written inside runs/ (GATE.md section 6). The first planted copies, made before this change, are in
    # evidence/planted/ (review of ee1ce0b, finding 9).
    out = HERE / "runs" / "planted" / run_dir.name
    files = policy.Files(HERE, HERE / "runs")
    j = json.loads(json.dumps(rep))
    next(x for x in j["boards"] if x["board"] == b["board"])["fetched"] = planted
    files.write(out / "report-json-planted.json", jdump(j))
    files.write(out / "report-json-planted.md", md.encode())
    row_old = f"| {b['board']} | {b['watcher']} | {b['status']} | {true} |"
    row_new = f"| {b['board']} | {b['watcher']} | {b['status']} | {planted} |"
    assert md.count(row_old) == 1
    files.write(out / "report-md-planted.json", jdump(rep))
    files.write(out / "report-md-planted.md", md.replace(row_old, row_new).encode())
    note = (f"# PLANTED errors (not a real report)\n\nCopies of `{a.run_dir}/report.*` with one number changed: "
            f"{b['board']} fetched {true} (what the trace and the raw bytes say) -> {planted}.\n\n"
            f"- `report-json-planted.json` + the real `report.md`: the change is in the JSON only.\n"
            f"- the real `report.json` + `report-md-planted.md`: the change is in the Markdown only.\n")
    # A number inside a claim, in both copies (added after the review of ee1ce0b, finding 3).
    pay = next(((k, c) for k in rep["kept"] for c in k["claims"] if c["type"] == "pay" and c["result"] == "verified"
                and c["says"].startswith("$")), None)
    if pay:
        k, c = pay
        first = c["says"].split("-")[0]
        j = json.loads(json.dumps(rep))
        jc = next(x for kk in j["kept"] if kk["posting"] == k["posting"] for x in kk["claims"] if x["type"] == "pay")
        jc["says"] = c["says"].replace(first, "$99,000", 1)
        files.write(out / "report-pay-planted.json", jdump(j))
        files.write(out / "report-pay-planted.md", md.replace(c["says"], jc["says"], 1).encode())
        note += (f"- `report-pay-planted.json` + `report-pay-planted.md`: {k['posting']}'s pay claim says {first} in the real "
                 f"report (what the check recomputed from the posting); both copies say $99,000.\n")
    files.write(out / "PLANTED.md", note.encode())
    print(f"planted {b['board']} fetched {true} -> {planted}" + (f", and {pay[0]['posting']} pay -> $99,000" if pay else "")
          + f" in {out.relative_to(HERE)}")
    return 0


def scratch_copy(name, upto=None):
    """A scratch notes folder inside runs/ holding byte-identical copies of runs/memory's versions 0..upto."""
    src = HERE / "runs" / "memory"
    dst = HERE / "runs" / name / "memory"
    dst.mkdir(parents=True)
    s = store.Store(src, runs_root=HERE / "runs")
    for n in s.versions():
        if upto is not None and n > upto:
            break
        shutil.copy2(s.path(n), dst / s.path(n).name)
    return f"runs/{name}/memory"


def cmd_premortem(a):
    seed = "seed/replay-map-20261125.json"
    tag = f"premortem-{a.trigger}-{stamp()}"
    memory = scratch_copy(tag, a.upto)
    if a.trigger == "T2":
        code, run_dir = run("SEEDED", seed, barrier=True, memory=memory, run_id=f"{tag}-run", wrong_version="WV1")
        return code
    if a.trigger == "T3":
        bdir = HERE / "runs" / tag / "barrier"
        bdir.mkdir(parents=True)
        import threading
        results = {}

        def one(i):
            results[i] = run("SEEDED", seed, watchers=["A"], memory=memory, run_id=f"{tag}-copy{i}",
                             barrier_dir=bdir, barrier_count=2, quiet=True)
        ts = [threading.Thread(target=one, args=(i,)) for i in (1, 2)]
        for t in ts:
            t.start()
        for t in ts:
            t.join()
        for i in (1, 2):
            e = json.loads((HERE / "runs" / f"{tag}-copy{i}" / "A" / "ended.json").read_text())
            w = json.loads((HERE / "runs" / f"{tag}-copy{i}" / "A" / "write.json").read_text()) if (
                HERE / "runs" / f"{tag}-copy{i}" / "A" / "write.json").exists() else {}
            print(f"copy {i} of watcher A: {e['state']}" + (f", wrote v{e['version']:04d}" if e.get("version") is not None else "")
                  + (f"; overlap with the other copy: {len(w.get('compare', {}).get('overlap', []))} facts" if w.get("compare") else ""))
        return 0
    print("T1 runs on the real notes: python3 -m js4 run --seeded seed/replay-map-20261125.json --barrier")
    return 2


def cmd_recheck(a):
    """Re-run, read-only, today's checks over a past run's saved files: the edges, notes verify,
    check-report, and P7's checks on every saved claim. Prints what differs from what the run recorded."""
    from js4 import checks, sourcetext
    run_dir = HERE / a.run_dir
    lines = [f"# recheck of {a.run_dir} with the code at this commit"]
    for wd in sorted(p for p in run_dir.iterdir() if (p / "claims.json").exists()):
        w = wd.name
        for e in sorted(edges.ALL):
            pr = edges.ALL[e](run_dir, w, HERE)
            lines.append(f"{w} {e}: " + ("holds" if not pr else f"FAILS {pr[:2]}"))
        nr = json.loads((wd / "notes-read.json").read_text())
        notes = json.loads((HERE / nr.get("memory", "runs/memory") / f"notes-v{nr['version']:04d}.json").read_text())
        obs = json.loads((wd / "observations.json").read_text())
        lk = {}
        for l in (wd / "lookups.jsonl").read_text().splitlines():
            if l.strip():
                x = json.loads(l)
                lk[x["posting"]] = x
        saved = {r["claim"]: r for r in json.loads((wd / "verified.json").read_text())}
        mode = json.loads((wd / "ended.json").read_text())["mode"]
        for c in json.loads((wd / "claims.json").read_text()):
            ats, token, pid = c["posting"].split(":")
            raw = (HERE / obs[token]["raw_file"]).read_bytes()
            l = lk.get(c["posting"])
            ctx = {"mode": mode, "ats": ats, "token": token, "id": pid, "raw": raw, "job": sourcetext.find(ats, raw, pid),
                   "notes_read": notes, "notes_version": nr["version"],
                   "board_prev_observed_at": ((notes["boards"].get(token) or {}).get("last_ok") or {}).get("observed_at"),
                   "lookup": l, "lookup_body": (HERE / l["body_file"]).read_bytes() if l and l.get("body_file") else None,
                   "no_lookup_reason": saved[c["id"]]["reason"] if saved[c["id"]]["result"] == "not-checked" else None}
            now = checks.verify(c, ctx)
            same = now["result"] == saved[c["id"]]["result"]
            lines.append(f"{w} {c['id']}: recorded {saved[c['id']]['result']}, now {now['result']}"
                         + ("" if same else f"  <-- CHANGED: {now['reason'] or now['establishes']}"))
    lines.append("check-report: " + ("passed" if not check_report.check(run_dir, HERE) else
                                     f"FINDINGS {check_report.check(run_dir, HERE)}"))
    print("\n".join(lines))
    return 0


def cmd_demo_injection(a):
    from js4 import injection
    return injection.demo(HERE, run)


def main(argv=None):
    ap = argparse.ArgumentParser(prog="js4")
    ap.add_argument("--memory", default="runs/memory", help="the notes folder, inside runs/")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("init")
    c = sub.add_parser("check-plan")
    c.add_argument("--seeded")
    r = sub.add_parser("run")
    r.add_argument("--seeded", help="SEEDED: answer list requests from this replay map, not the network")
    r.add_argument("--barrier", action="store_true", help="premortem T1: both watchers wait after reading, before writing")
    r.add_argument("--watchers")
    r.add_argument("--run-id")
    n = sub.add_parser("notes")
    n.add_argument("what", choices=["verify", "show", "diff"])
    n.add_argument("args", nargs="*")
    e = sub.add_parser("edge")
    e.add_argument("run_dir")
    e.add_argument("edge", choices=sorted(edges.ALL))
    e.add_argument("--watcher", required=True)
    k = sub.add_parser("check-report")
    k.add_argument("run_dir")
    k.add_argument("--report-json")
    k.add_argument("--report-md")
    pl = sub.add_parser("plant")
    pl.add_argument("run_dir")
    pm = sub.add_parser("premortem")
    pm.add_argument("trigger", choices=["T1", "T2", "T3"])
    pm.add_argument("--upto", type=int, help="copy versions 0..UPTO of runs/memory into the scratch notes")
    sub.add_parser("demo-injection")
    rc = sub.add_parser("recheck")
    rc.add_argument("run_dir")
    a = ap.parse_args(argv)
    return {"init": cmd_init, "check-plan": cmd_check_plan, "run": cmd_run, "notes": cmd_notes, "edge": cmd_edge,
            "check-report": cmd_check_report, "plant": cmd_plant, "premortem": cmd_premortem,
            "demo-injection": cmd_demo_injection, "recheck": cmd_recheck}[a.cmd](a)


if __name__ == "__main__":
    try:
        sys.exit(main())
    except policy.PolicyViolation as e:
        print(f"stopped: {e}", file=sys.stderr)
        sys.exit(4)
