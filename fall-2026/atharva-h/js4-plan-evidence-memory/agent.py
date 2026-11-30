"""Job-Search Agent 4: one run of PLAN.md, steps S0 to S10, with a named check on every edge.

    python3 agent.py run [--label NAME] [--no-live-claims]

Exits (PLAN.md "Stop conditions"): finished 0, incomplete 1, budget-exhausted 2, error 3.
Everything a run writes is under runs/<id>/ and state/. The trace is written even when a step fails.
"""
import argparse
import datetime as dt
import json
import sys
import traceback

import checks
import claims_step
import collect
import diff as D
import filter as F
import memory as M
import preflight
import snapshot
from policy import Policy, PolicyViolation
from store import VersionedStore
from tracing import Trace, TracingTools

EXIT_CODES = {"finished": 0, "incomplete": 1, "budget-exhausted": 2, "error": 3}


class Stop(Exception):
    """A failed edge check that can't be recovered from: the run ends with `error`."""

    def __init__(self, check, why):
        super().__init__(f"{check}: {why}")
        self.check, self.why = check, why


def run(label=None, live_claims=True, policy=None, now=None, ask=claims_step.ask, sleep=None, root="."):
    trace = Trace()
    tools = TracingTools(policy or Policy(), trace)
    stamp = (now or dt.datetime.now(dt.timezone.utc)).strftime("%Y-%m-%dT%H%M%SZ")
    run_id = stamp + (f"_{label}" if label else "")
    run_dir = f"runs/{run_id}"
    incomplete, out = [], {"run": run_id}
    tools.make_run_dir(run_dir)
    try:
        # S0
        trace.enter("S0")
        plan, plan_md, config = preflight.load()
        problems, info = preflight.check(plan, plan_md, config)
        trace.event("E0_preflight", result="pass" if not problems else "fail", problems=problems)
        if problems:
            raise Stop("E0_preflight", "; ".join(problems))
        boards, budgets = config["boards"], plan["budgets"]

        # S1
        trace.enter("S1")
        manifest = json.loads(tools.read_text("config/baseline_manifest.json"))
        base, problems = snapshot.baseline(tools, manifest, boards)
        trace.event("E1_baseline", result="pass" if not problems else "fail", problems=problems)
        if problems:
            raise Stop("E1_baseline", "; ".join(problems))
        tools.write_text(f"{run_dir}/baseline_snapshot.json", json.dumps(
            {k: {kk: vv for kk, vv in v.items() if kk != "postings"} for k, v in base.items()}, indent=1) + "\n")
        mem = VersionedStore(tools, "state/memory.json", trace)
        notes = VersionedStore(tools, "state/notes.json", trace)
        if mem.read()["revision"] == 0:
            mem.write(0, M.seed(base), "S1 seed", note="seeded from the frozen JS3 baseline (23 files)")

        # S2
        trace.enter("S2")
        results, stats = collect.collect(tools, trace, run_dir, boards, budgets, sleep=sleep)
        out["collection"] = stats
        missing = [k for k in (snapshot.board_key(b) for b in boards)
                   if k not in results and k not in stats["unvisited"]]
        trace.event("E2_collected", result="pass" if not missing else "fail", missing=missing)
        if missing:
            raise Stop("E2_collected", f"no saved response and no error event for {missing}")
        if stats["exit_reason"] and stats["exit_reason"].startswith("error"):
            raise Stop("S2", stats["exit_reason"])

        # S3
        trace.enter("S3")
        fresh = snapshot.fresh(tools, run_dir, run_id, [b for b in boards if snapshot.board_key(b) in results], results)
        for b in boards:
            fresh.setdefault(snapshot.board_key(b), {"status": "failed", "reason": "unvisited: budget", "ids": None})
        for k, f in fresh.items():
            trace.event("snapshot", board=k, status=f["status"], reason=f.get("reason"),
                        postings=len(f["ids"]) if f.get("ids") is not None else None)
        trace.event("E3_parsed", result="pass")

        # S4
        trace.enter("S4")
        diff_out = D.diff(base, fresh)
        for k, d in diff_out.items():
            trace.event("diff", board=k, status=d["status"], reason=d.get("reason"), new=len(d["new"]),
                        absent=len(d["absent"]), present=d.get("present", 0))
            if d["status"] != "ok":
                incomplete.append(f"{k}: {d['status']}: {d.get('reason')}")
        bad = [k for k, d in diff_out.items() if d["status"] != "ok" and (d["new"] or d["absent"])]
        trace.event("E4_diff", result="pass" if not bad else "fail", bad=bad)
        if bad:
            raise Stop("E4_diff", f"a failed or suspect board made claims: {bad}")
        tools.write_text(f"{run_dir}/diff.json", json.dumps(diff_out, indent=1) + "\n")

        # S5
        trace.enter("S5")
        postings = [p for k, f in fresh.items() if f["status"] == "ok" for p in f["postings"]]
        verdicts = {p["key"]: F.evaluate(p, "1.2") for p in postings}
        bad = checks.e5_problems(verdicts)
        for k, v in verdicts.items():
            trace.event("verdict", key=k, verdict=v["verdict"])
        trace.event("E5_verdicts", result="pass" if not bad else "fail", bad=bad[:5])
        if bad:
            raise Stop("E5_verdicts", f"{len(bad)} verdicts give no reason")
        tools.write_text(f"{run_dir}/verdicts.json", json.dumps(verdicts, indent=1) + "\n")
        kept = [p for p in postings if verdicts[p["key"]]["verdict"] == "keep"]

        # S6 (optional)
        trace.enter("S6")
        records, cstats = claims_step.run_claims(tools, trace, run_dir, kept, budgets, live=live_claims, ask=ask)
        out["claims"] = cstats
        bad = [k for k, r in records.items() for prop, lab in (r.get("labels") or {}).items()
               if lab["status"] in ("supported", "contradicted") and not claims_step.found(lab["quote"],
                                                                                      next(p for p in kept if p["key"] == k))]
        trace.event("E6_claims", result="pass" if not bad else "fail", bad=bad)
        if bad:
            raise Stop("E6_claims", f"supported without a found quote: {bad}")
        unverified = [k for k, r in records.items() if any(l["status"] == "unverified" for l in (r.get("labels") or {}).values())]
        incomplete += [f"{k}: an attempted claim is unverified" for k in unverified]

        # S7
        trace.enter("S7")
        present = {k: f["ids"] for k, f in fresh.items() if f["status"] == "ok"}
        mem_before = mem.read()["data"]
        mem_changes = {k: M.changes(mem_before, k, fresh) for k, f in fresh.items() if f["status"] == "ok"}
        results_c = (checks.c1_present(tools, fresh, boards, present) + checks.c2_new(tools, base, fresh, boards, diff_out)
                     + checks.c3_quotes(kept, records)
                     + checks.c5_since_last(tools, mem_before, fresh, boards, mem_changes))
        facts = {p["key"]: {"title": p["title"], "location": checks.location_claim(p),
                            "sponsorship": checks.sponsorship_claim(p), "pay": checks.pay_claim(p)} for p in kept}
        for c in results_c:
            trace.event("check", **{k: v for k, v in c.items() if k in ("check", "board", "key", "what", "result")})
        failed = [c for c in results_c if c["result"] == "fail"]
        trace.event("E7_checks", result="pass", recorded=len(results_c), failed=len(failed))
        incomplete += [f"{c['check']} failed: {c.get('board') or c.get('key')} {c.get('what', '')}" for c in failed]
        tools.write_text(f"{run_dir}/checks.json", json.dumps({"results": results_c, "facts": facts}, indent=1) + "\n")

        # S8
        trace.enter("S8")
        worker_events = M.two_workers(mem, notes, boards, fresh, diff_out, verdicts, trace)
        unsafe = [e for e in worker_events if e["result"].startswith("merge unsafe")]
        committed_ok = all(e["result"] != "rejected" or any(
            x["file"] == e["file"] and x["worker"] == e["worker"] and x["result"].startswith("re-read")
            for x in worker_events) or unsafe for e in worker_events)
        trace.event("E8_memory", result="pass" if committed_ok else "fail", events=worker_events)
        incomplete += [f"{e['file']}: {e['worker']}: {e['result']}" for e in unsafe]

        # S9
        trace.enter("S9")
        exit_ = "budget-exhausted" if stats["exit_reason"] else ("incomplete" if incomplete else "finished")
        summary = {"run": run_id, "exit": exit_, "incomplete": incomplete, "totals": totals(diff_out, kept, records, trace),
                   "collection": stats, "claims": cstats, "workers": worker_events}
        c4 = checks.c4_totals(summary, trace.events)
        trace.event("E9_report", result=c4["result"], mismatches=c4["mismatches"])
        if c4["result"] != "pass":
            tools.write_text(f"{run_dir}/js4_summary.REFUSED.json", json.dumps(dict(summary, c4=c4), indent=1) + "\n")
            raise Stop("E9_report", f"the summary does not match the trace: {c4['mismatches']}")
        summary["c4"] = c4
        tools.write_text(f"{run_dir}/js4_summary.json", json.dumps(summary, indent=1) + "\n")
        tools.write_text(f"{run_dir}/js4_report.md", report(summary, base, fresh, diff_out, kept, records, facts,
                                                            results_c, mem.read(), notes.read()))
        out.update(exit=exit_, summary=summary)
    except Stop as e:
        trace.event("stop", check=e.check, why=e.why)
        out.update(exit="error", reason=str(e))
    except PolicyViolation as e:
        trace.event("stop", check="policy", why=str(e))
        out.update(exit="error", reason=f"policy: {e}")
    except Exception as e:  # noqa: BLE001 - recorded in the trace, never swallowed silently
        trace.event("crash", error=f"{type(e).__name__}: {e}", where=traceback.format_exc()[-800:])
        out.update(exit="error", reason=f"{type(e).__name__}: {e}")
    finally:
        # S10: the runtime write audit, then the trace itself
        trace.enter("S10")
        audit = audit_writes(trace.events, preflight.load()[0])
        trace.event("E10_write_audit", result=audit["result"], violations=audit["violations"])
        if audit["result"] != "pass":
            out.update(exit="error", reason=f"E10_write_audit: {audit['violations']}")
        out["write_audit"] = audit
        tools.write_text(f"{run_dir}/trace.jsonl", trace.jsonl())
        tools.write_text(f"{run_dir}/run.json", json.dumps({k: v for k, v in out.items() if k != "summary"},
                                                           indent=1, default=str) + "\n")
    return run_dir, out


def totals(diff_out, kept, records, trace):
    return {
        "boards_ok": sum(d["status"] == "ok" for d in diff_out.values()),
        "boards_failed": sum(d["status"] == "failed" for d in diff_out.values()),
        "boards_suspect": sum(d["status"] == "suspect" for d in diff_out.values()),
        "postings_present": sum(d.get("present", 0) for d in diff_out.values() if d["status"] == "ok"),
        "new": sum(len(d["new"]) for d in diff_out.values()),
        "absent": sum(len(d["absent"]) for d in diff_out.values()),
        "kept": len(kept),
        "claims_skipped": sum("labels" not in r for r in records.values()),
        "claims_unverified": sum(any(l["status"] == "unverified" for l in (r.get("labels") or {}).values())
                                 for r in records.values()),
        "store_rejected": sum(1 for e in trace.events if e["event"] == "store" and e.get("result") == "rejected"),
    }


def audit_writes(events, plan):
    """S10: every write in the trace, against the tokens of the step that made it (PLAN v1.1, #5)."""
    tokens = {s["id"]: set(s["permissions"]) for s in plan["steps"]}
    violations = []
    for e in events:
        if e["event"] != "write":
            continue
        path, step = e["path"], e["step"]
        need = "write:state" if path.startswith("state/") else "write:runs" if path.startswith("runs/") else None
        if need is None:
            violations.append({"step": step, "path": path, "why": "outside runs/ and state/"})
        elif need not in tokens.get(step, set()):
            violations.append({"step": step, "path": path, "why": f"{step} has no {need}"})
    return {"result": "pass" if not violations else "fail", "writes": sum(e["event"] == "write" for e in events),
            "violations": violations}


def md(s):
    """Posting text in the report is data: shown inside code spans, never as markdown or instructions."""
    return "`" + str(s).replace("`", "'").replace("\n", " ") + "`"


def report(summary, base, fresh, diff_out, kept, records, facts, results_c, mem, notes):
    t = summary["totals"]
    lines = [f"# JS4 run {summary['run']}", "", f"**Exit:** `{summary['exit']}`", ""]
    if summary["incomplete"]:
        lines += ["**Why not finished:**", ""] + [f"- {x}" for x in summary["incomplete"]] + [""]
    lines += ["## Boards: baseline vs today", "",
              "| Board | Baseline fetched | Baseline postings | Today | Present today | New | Absent from today's response |",
              "|---|---|---|---|---|---|---|"]
    for k, d in diff_out.items():
        lines.append(f"| {k} | {d['baseline_fetched']} | {len(base[k]['ids'])} | {d['status']}"
                     f"{' (' + d['reason'] + ')' if d.get('reason') else ''} | {d.get('present', '—')} | "
                     f"{len(d['new'])} | {len(d['absent'])} |")
    lines += ["", f"**Totals (each recomputed from the trace by C4: {summary['c4']['result']}):** "
              + ", ".join(f"{k} {v}" for k, v in t.items()), "",
              "## Fresh is not true: remembered postings absent from today's successful response", "",
              "Memory listed these as present in the baseline. Each is absent from a successful, non-suspect "
              "response for its board today. That is all it shows: **absent from this board response, not "
              "confirmed closed.**", ""]
    shown = 0
    for k, d in diff_out.items():
        for pid in d["absent"][:2]:
            e = mem["data"]["entries"][f"{k}/{pid}"]
            lines.append(f"- {k}/{pid} {md(e['title'])}: last seen {e['last_seen']['fetched']} "
                         f"({e['last_seen']['label']}, `{e['last_seen']['raw']}`); absent from run "
                         f"`{e['absent_from']['run']}`")
            shown += 1
    lines += ["" if shown else "_None today._", "", "## Since the previous run (memory, checked by C5)", "",
              "Changes against memory's latest successful snapshot of each board, not the frozen baseline.", "",
              "| Board | Previous snapshot fetched | Newly absent | Newly present |", "|---|---|---|---|"]
    for x in [c for c in results_c if c["check"] == "C5"]:
        if x["result"] != "skip":
            lines.append(f"| {x['board']} | {x['previous_fetched']} | {x['newly_absent']} | {x['newly_present']} |")
    lines += ["", "## Kept postings (filter v1.2) and their checked claims", ""]
    for p in kept:
        f, r = facts[p["key"]], records[p["key"]]
        lines += [f"### {md(p['title'])} ({p['key']})", "",
                  f"- **Present in today's response:** yes, `{fresh[p['board']]['raw']}` (C1)",
                  f"- **Location:** {md(f['location'].get('quote', 'not stated'))}",
                  f"- **Sponsorship:** {f['sponsorship']['status']}"
                  + (f", {md(f['sponsorship']['quote'])}" if f["sponsorship"].get("quote") else ""),
                  f"- **Pay:** {f['pay']['status']}" + (": " + ", ".join(
                      md(a["quote"]) + (f" ({a['period_words']})" if a["period_words"] else "") for a in f["pay"]["amounts"])
                      if f["pay"].get("amounts") else ""),
                  f"- **Claims:** {r['origin']}"]
        for prop, lab in (r.get("labels") or {}).items():
            lines.append(f"  - {prop}: **{lab['status']}**" + (f", {md(lab['quote'])}" if lab.get("quote") else ""))
        lines.append("")
    c = {}
    for x in results_c:
        c.setdefault(x["check"], {"pass": 0, "fail": 0, "skip": 0})[x["result"]] += 1
    lines += ["## Checks", "", "| Check | Pass | Fail | Skipped |", "|---|---|---|---|"]
    lines += [f"| {k} | {v['pass']} | {v['fail']} | {v['skip']} |" for k, v in sorted(c.items())]
    lines += [f"| C4 (report totals vs trace) | {'1' if summary['c4']['result'] == 'pass' else '0'} | "
              f"{'0' if summary['c4']['result'] == 'pass' else '1'} | 0 |", "",
              "## Memory and notes writes (two workers)", "", "| File | Worker | Result | Revision |", "|---|---|---|---|"]
    lines += [f"| {e['file']} | {e['worker']} | {e['result']} | {e.get('revision', e.get('current', ''))} |"
              for e in summary["workers"]]
    lines += ["", f"Memory is at revision {mem['revision']}; notes at revision {notes['revision']}.", ""]
    return "\n".join(lines) + "\n"


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = p.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run")
    r.add_argument("--label")
    r.add_argument("--no-live-claims", action="store_true")
    args = p.parse_args(argv)
    run_dir, out = run(label=args.label, live_claims=not args.no_live_claims)
    print(f"{out['exit']}: {run_dir}" + (f" ({out.get('reason')})" if out.get("reason") else ""))
    for x in (out.get("summary") or {}).get("incomplete", []):
        print(f"  {x}")
    return EXIT_CODES[out["exit"]]


if __name__ == "__main__":
    sys.exit(main())
