"""JS4 runner. Every subcommand passes the plan gate first (gate.py); `premortem` also needs the premortem gate.

  python3 run.py day --date 2026-11-10 --seeded         # S0-S7 from saved raw; S6 writes memory, watchers write notes
  python3 run.py day --date 2026-11-25 --seeded
  python3 run.py day --date <today>                      # live fetch (allow-listed GET), then S2-S6
  python3 run.py diff 2026-11-10 2026-11-25              # two-day diff
  python3 run.py live-check --date <today> --sample 20   # C-LIVE against memory: "fresh is not true"
  python3 run.py plant --date 2026-11-25                 # planted 42-vs-99 summary error, caught by C-SUMMARY
  python3 run.py recheck-silent --date 2026-11-30       # C-SILENT + C-MENTIONS on recorded claims, planted relabels (reads only)
  python3 run.py premortem --cas off|on                  # S6 vs C-LIVE race on state.json, on purpose (scratch)

Outputs go to out/<name>/ ; memory lives in state/ (versions in state/versions/).
"""
import argparse
import json
import random
import shutil
import sys
from pathlib import Path

from jsagent4 import checks, claims, collect, edges, gate, memory, report, watchers

HERE = Path(__file__).resolve().parent
STATE, NOTES, OUT = HERE / "state", HERE / "state" / "notes.jsonl", HERE / "out"
BUDGETS = json.loads((HERE / "config" / "budgets.json").read_text())


def dump(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, indent=1, ensure_ascii=False, sort_keys=True))


def gather(date, seeded, budget):
    raw = HERE / "data" / "raw" / date
    if seeded and not raw.exists():
        sys.exit(f"STOP: no saved raw for {date} ({raw})")
    postings, rep = collect.collect(raw, offline=seeded, budget=budget)
    return raw, postings, rep


def stop_on_edge(out, edge_results, label):
    """PLAN s3 in code: an edge condition that fails stops the run before the next step."""
    dump(out / "edges.json", edge_results)
    bad = [e for e in edge_results if not e["ok"]]
    if bad:
        dump(out / "stopped.json", {"reason": "edge condition failed", "edges": bad, "memory": "not written"})
        print(f"STOPPED at {bad[0]['edge']}: {bad[0]['detail']}. Memory not written. ({label})")
        return True
    return False


def cmd_day(a):
    memory.ensure(STATE)  # S0 (PLAN s1/s2): pre-run setup, memory exists at v0 before S1
    budget = collect.Budget(BUDGETS["max_requests_per_run"])
    label = f"{a.date} ({'SEEDED from data/raw/' + a.date if a.seeded else 'LIVE fetch'})"
    raw, postings, rep = gather(a.date, a.seeded, budget)
    out = OUT / f"day-{a.date}"
    dump(out / "board-report.json", rep)
    failed = sorted(b for b, r in rep.items() if r["status"] != "ok")
    if len(failed) == len(rep):  # nothing to continue with
        dump(out / "stopped.json", {"reason": "every board failed", "boards": failed, "memory": "not written"})
        print(f"STOPPED: every board failed {failed}; memory not written. See {out}/board-report.json")
        return 2
    if failed:  # PLAN s2: continue with the boards that worked; the failed board is not zero postings
        print(f"PARTIAL: board(s) {failed} failed; continuing with the others. Their remembered postings are left "
              f"as they were (not marked gone). See {out}/board-report.json")
    dump(out / "postings.json", postings)
    edges_run = [edges.s1_s2(raw, rep), edges.s2_s3(postings)]
    if stop_on_edge(out, edges_run, label):
        return 4
    before = memory.load(STATE)  # PLAN s2 clarification: read the existing version (no write) before S4
    dump(out / "memory-read.json", {"read_version": before["version"], "postings_known": len(before["postings"]),
                                    "used_for": "previously-seen lookup ('new' claims)"})
    # PLAN s4 rule added 2026-11-30 (review R2): a board whose last run failed has a hole in memory
    gaps = {b: memory.gap(before, b) for b in rep if rep[b]["status"] == "ok" and memory.gap(before, b)}
    if gaps:
        print(f"GAP: board(s) {sorted(gaps)} failed on their last run; unseen postings there are 'returning after an "
              f"unverified gap', not new")
    cl = []
    for p in postings:
        cl += claims.claims_for(p, listed_today=True, seen_before=p["id"] in before["postings"],
                                gap=gaps.get(p["board"]))
    dump(out / "claims.json", cl)
    edges_run.append(edges.s3_s4(cl, postings))
    if stop_on_edge(out, edges_run, label):
        return 4
    jobs, res, checked = {}, [], []
    for c in cl:
        if c["kind"] in ("work_auth", "pay", "remote"):
            checked.append(c)
            j = jobs.setdefault(c["posting"], collect.raw_job(raw, c["posting"]))
            if c["kind"] == "work_auth":  # C-SILENT for 'silent' claims (added 2026-11-30 after the audit)
                if c["value"] == "silent":
                    res.append(checks.check_silent(c, j))
                else:
                    res.append(checks.check_quote(c, j))
                    if c["value"] == "mentions":  # C-MENTIONS: the quote must be work-auth in meaning, not just exist
                        res.append(checks.check_mentions(c, j))
            elif c["kind"] == "pay":
                res.append(checks.check_pay(c, j))
                if c.get("quote"):
                    res.append(checks.check_quote(c, j))
            else:
                res.append(checks.check_remote(c, j))
    dump(out / "checks.json", res)
    edges_run.append(edges.s1_s4(checked, raw))
    if stop_on_edge(out, edges_run, label):
        return 4
    trace = report.trace_numbers(postings, res)
    trace["boards.failed"] = len(failed)
    summary = report.render(trace, label + (f"; FAILED boards: {', '.join(failed)}" if failed else ""))
    sc = checks.check_summary(summary, trace)
    (out / "summary.md").write_text(summary)
    dump(out / "trace.json", trace)
    dump(out / "summary-check.json", sc)
    edges_run.append(edges.s4_s5(sc, trace, res))
    if stop_on_edge(out, edges_run, label):
        return 4
    by_posting = {}
    for r in res:
        by_posting.setdefault(r["posting"], {})[r["check"]] = r["verdict"]
    # S6: ONE compare-and-set write against the version read before S4 (PLAN s2 clarification, s4 stale rule)
    new_state = memory.apply_listing(memory.apply_board_status(before, rep, a.date), postings, a.date,
                                     f"listing {label}", by_posting, str((out / "checks.json").relative_to(HERE)),
                                     gaps=gaps)
    s6 = memory.commit(STATE, before, new_state, "S6 day " + a.date)
    dump(out / "memory-write.json", s6)
    if s6["outcome"] != "written":
        print(f"STOPPED at S6: {s6['detail']}. Latest is v{s6['latest_version']} by {s6['latest_written_by']}; "
              f"nothing written, watchers not run. Re-run to read the new version.")
        return 5
    # S7: two watchers read the committed version and append to the shared notes
    notes_before = len(watchers.read_notes(NOTES))
    outcomes = [watchers.run_watcher(w, STATE, NOTES, postings, a.date, failed_boards=failed)
                for w in watchers.WATCHERS]
    dump(out / "watchers.json", outcomes)
    after = memory.load(STATE)
    edges_run += [edges.s4_s6(after, [p["id"] for p in postings], a.date),
                  edges.s6_s7(outcomes, watchers.read_notes(NOTES)[notes_before:])]
    dump(out / "edges.json", edges_run)
    fails = sum(1 for r in res if r["verdict"] == "fail")
    bad_edges = [e["edge"] for e in edges_run if not e["ok"]]
    print(f"{label}: {len(postings)} postings, {len(cl)} claims, {len(res)} checks ({fails} fail); "
          f"S6 memory v{s6['read_version']} -> v{s6['version']}; watchers {[o['watcher'] + ': ' + o['outcome'] for o in outcomes]}; "
          f"requests used {budget.used}; "
          f"edges {'all 7 pass' if not bad_edges else 'FAILED after write: ' + str(bad_edges)}")
    return 0 if not bad_edges else 4


def cmd_diff(a):
    # PLAN s4 rule added 2026-11-30 (review R1): last successful snapshot per board; a failed board is incomplete
    d = report.diff_days(HERE / "data" / "raw", a.day1, a.day2)
    dump(OUT / f"diff-{a.day1}-to-{a.day2}.json", d)
    inc = {b: r["reason"] for b, r in d["boards"].items() if r["status"] == "incomplete"}
    older = {b: r["day1_snapshot"] for b, r in d["boards"].items() if r.get("day1_snapshot") not in (None, a.day1)}
    print(f"{a.day1} -> {a.day2} (from saved raw): kept {d['kept']}, added {len(d['added'])}, "
          f"removed {len(d['removed'])}, changed {len(d['changed'])}"
          + (f"; INCOMPLETE boards (not counted): {inc}" if inc else "")
          + (f"; day-1 side uses last successful snapshot {older}" if older else ""))
    return 0


def cmd_live_check(a):
    st = memory.ensure(STATE)  # S0
    live = sorted(i for i, r in st["postings"].items() if r.get("listed", {}).get("value"))
    if not live:
        sys.exit("STOP: memory lists nothing as listed; run `day` first")
    n = min(a.sample, BUDGETS["max_liveness_checks_per_run"])
    rng = random.Random(a.seed)
    # Prefer postings memory saw on the OLDEST day only (most likely gone), then a random rest.
    stale = [i for i in live if st["postings"][i]["last_listed"]["date"] != max(
        r["last_listed"]["date"] for r in st["postings"].values())]
    pick = (rng.sample(stale, min(len(stale), n // 2)) if stale else [])
    pick += rng.sample([i for i in live if i not in pick], n - len(pick))
    budget = collect.Budget(BUDGETS["max_requests_per_run"])
    res, unchecked, stop = [], [], None
    for i, pid in enumerate(pick):
        try:
            res.append(checks.check_live({"posting": pid, "kind": "live", "value": True}, budget=budget))
        except collect.BudgetExceeded as e:  # PLAN s4: stop requesting, report what is still unchecked
            stop, unchecked = str(e), pick[i:]
            break
    gone = memory.fresh_not_true(st, res)
    new = memory.apply_live_checks(st, res, a.date)
    w = memory.commit(STATE, st, new, "C-LIVE " + a.date)
    out = OUT / f"live-check-{a.date}"
    dump(out / "checks.json", res)
    dump(out / "fresh-not-true.json", gone)
    dump(out / "memory-write.json", w)
    if stop:
        dump(out / "unchecked.json", {"reason": stop, "unchecked": unchecked})
        print(f"STOPPED requesting: {stop}. {len(unchecked)} postings still unchecked: {out}/unchecked.json")
    unknown = sum(1 for r in res if r["verdict"] == "unknown")
    print(f"C-LIVE on {len(res)} postings memory says are listed: {len(gone)} gone now, {unknown} unknown (left as "
          f"unknown, not gone); memory {w['outcome']} v{w['read_version']} -> v{w.get('version', w.get('latest_version'))}; "
          f"requests used {budget.used}")
    return 0 if w["outcome"] == "written" else 5


def cmd_plant(a):
    src = OUT / f"day-{a.date}"
    trace = json.loads((src / "trace.json").read_text())
    key = a.key or "C-QUOTE.pass"
    real = trace[key]
    wrong = a.wrong if a.wrong is not None else real + 57
    summary = report.render(trace, f"{a.date} PLANTED ERROR in {key}", plant=(key, wrong))
    sc = checks.check_summary(summary, trace)
    out = OUT / f"plant-{a.date}"
    out.mkdir(parents=True, exist_ok=True)
    (out / "summary-planted.md").write_text(summary)
    dump(out / "summary-check.json", sc)
    caught = [r for r in sc if r["verdict"] == "fail"]
    print(f"planted {key}: trace {real}, summary {wrong}. C-SUMMARY failures: {[r['detail'] for r in caught]}")
    return 0 if caught else 1


def cmd_recheck_silent(a):
    """C-SILENT and C-MENTIONS on a recorded day, from saved raw + the recorded claims.json. Reads only; never writes
    memory. (1) every 'silent' work_auth claim; (2) every 'mentions' claim (does the quote mean work authorization?);
    (3) planted: each 'mentions' posting re-labelled 'silent' on purpose. C-SILENT must fail exactly those whose
    quote C-MENTIONS accepts as real work-authorization language."""
    src, raw = OUT / f"day-{a.date}", HERE / "data" / "raw" / a.date
    cl = [c for c in json.loads((src / "claims.json").read_text()) if c["kind"] == "work_auth"]
    job = lambda c: collect.raw_job(raw, c["posting"])
    silent = [checks.check_silent(c, job(c)) for c in cl if c["value"] == "silent"]
    ment = [checks.check_mentions(c, job(c)) for c in cl if c["value"] == "mentions"]
    real_ment = {r["posting"] for r in ment if r["verdict"] == "pass"}
    planted = [checks.check_silent(dict(c, value="silent", planted="was 'mentions'"), job(c))
               for c in cl if c["value"] == "mentions"]
    caught = {r["posting"] for r in planted if r["verdict"] == "fail"}
    out = OUT / f"silent-check-{a.date}"
    dump(out / "silent.json", silent)
    dump(out / "mentions.json", ment)
    dump(out / "planted.json", planted)
    for old_name in ("checks.json",):
        (out / old_name).unlink(missing_ok=True)
    from collections import Counter
    sv, mv = Counter(r["verdict"] for r in silent), Counter(r["verdict"] for r in ment)
    eeo = sum(1 for r in silent if "non-discrimination" in r["detail"])
    print(f"{a.date} (saved raw, recorded claims; memory not touched)")
    print(f"  C-SILENT on {len(silent)} 'silent' claims: {dict(sv)} ({eeo} pass with citizenship only in a "
          f"non-discrimination list)")
    print(f"  C-MENTIONS on {len(ment)} 'mentions' claims: {dict(mv)} (fail = quote is business 'sponsor' / card 'Visa')")
    print(f"  planted: {len(planted)} 'mentions' relabelled silent -> C-SILENT fails {len(caught)}; "
          f"agrees with C-MENTIONS on {len(caught & real_ment)} of {len(real_ment)} real statements; "
          f"fails where C-MENTIONS found no real statement: {sorted(caught - real_ment)}; "
          f"misses a real statement: {sorted(real_ment - caught)}")
    return 0 if caught == real_ment else 1


def cmd_premortem(a):
    """The shared-memory failure on purpose, in a scratch state folder (never state/).
    Two writers share state.json: S6 (a day run) and C-LIVE (a liveness run). Both READ the same version, then both
    write. With CAS on, the second write is rejected, the latest version is re-read and the conflict reported; nothing
    is overwritten. With CAS off, the second write silently replaces the first (a lost update).
    C-LIVE here is a SEEDED STAND-IN: no request is made; 'gone' means 'absent from the saved 2026-11-25 listing'."""
    gate.premortem_gate(HERE, require_commit=not a.no_commit_check)
    cas = a.cas == "on"
    scratch = OUT / f"premortem-cas-{a.cas}"
    shutil.rmtree(scratch, ignore_errors=True)
    scratch.mkdir(parents=True)
    memory.ensure(scratch)
    d1 = collect.collect(HERE / "data" / "raw" / "2026-11-10", offline=True)[0]
    d2 = collect.collect(HERE / "data" / "raw" / "2026-11-25", offline=True)[0]
    v0 = memory.load(scratch)
    memory.commit(scratch, v0, memory.apply_listing(v0, d1, "2026-11-10", "listing SEEDED day 1"), "S6 day 2026-11-10")
    shared = memory.load(scratch)  # both writers read THIS version
    ids2 = {p["id"] for p in d2}
    sample = sorted(shared["postings"])[: a.sample]
    stand_in = [{"posting": pid, "check": "C-LIVE (seeded stand-in)", "verdict": "pass" if pid in ids2 else "fail",
                 "detail": f"SEEDED stand-in, no request: in 2026-11-25 listing -> live now = {pid in ids2}"}
                for pid in sample]
    s6_new = memory.apply_listing(shared, d2, "2026-11-25", "listing SEEDED day 2")
    live_new = memory.apply_live_checks(shared, stand_in, "2026-11-25")
    order = [("S6 day 2026-11-25", s6_new), ("C-LIVE 2026-11-25 (stand-in)", live_new)]
    if a.order == "live-first":
        order.reverse()
    writes = [memory.commit(scratch, shared, st, who, cas=cas) for who, st in order]
    final = memory.load(scratch)
    d2_kept = sum(1 for pid in ids2 if final["postings"].get(pid, {}).get("last_listed", {}).get("date") == "2026-11-25")
    live_kept = sum(1 for pid in sample if "live_confirmed" in final["postings"].get(pid, {}))
    rejections = (scratch / "rejections.jsonl").read_text().splitlines() if (scratch / "rejections.jsonl").exists() else []
    result = {"cas": cas, "order": [w for w, _ in order], "both_read_version": shared["version"], "writes": writes,
              "final_version": final["version"], "final_written_by": final["written_by"],
              "day2_listing_in_memory": f"{d2_kept} of {len(ids2)}",
              "live_results_in_memory": f"{live_kept} of {len(sample)}",
              "rejections_logged": len(rejections)}
    dump(scratch / "result.json", result)
    print(json.dumps(result, indent=1))
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--no-commit-check", action="store_true",
                    help="skip the 'committed' half of the gates (markers still enforced). For a dry run only.")
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("day"); p.add_argument("--date", required=True); p.add_argument("--seeded", action="store_true")
    p = sub.add_parser("diff"); p.add_argument("day1"); p.add_argument("day2")
    p = sub.add_parser("live-check"); p.add_argument("--date", required=True)
    p.add_argument("--sample", type=int, default=20); p.add_argument("--seed", type=int, default=7)
    p = sub.add_parser("plant"); p.add_argument("--date", required=True); p.add_argument("--key")
    p.add_argument("--wrong", type=int)
    p = sub.add_parser("recheck-silent"); p.add_argument("--date", required=True)
    p = sub.add_parser("premortem"); p.add_argument("--cas", choices=["on", "off"], required=True)
    p.add_argument("--order", choices=["s6-first", "live-first"], default="s6-first")
    p.add_argument("--sample", type=int, default=40)
    a = ap.parse_args(argv)
    try:
        commit = gate.plan_gate(HERE, require_commit=not a.no_commit_check)
    except gate.GateClosed as e:
        print(f"GATE CLOSED (G-PLAN): {e}. Nothing ran.")
        return 3
    print(f"G-PLAN open (PLAN.md at {commit or 'uncommitted: --no-commit-check'})")
    try:
        return {"day": cmd_day, "diff": cmd_diff, "live-check": cmd_live_check, "plant": cmd_plant,
                "premortem": cmd_premortem, "recheck-silent": cmd_recheck_silent}[a.cmd](a)
    except gate.GateClosed as e:
        print(f"GATE CLOSED (G-PREMORTEM): {e}. Nothing ran.")
        return 3


if __name__ == "__main__":
    sys.exit(main())
