"""S7: the summary, and C-TRACE (PLAN.md §3, review #17).

`summary_from_workers` counts from the workers' in-memory results (the generator).
`recount` is separate code: it reopens the files on disk (raw bodies, claims, verdicts, version files) and counts
again. `c_trace` compares every number. One mismatch withholds the report.
"""

import gzip
import json
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def summary_from_workers(workers):
    s = {"boards": {}, "checks": {}}
    for w in workers:
        for b in w.board_results:
            s["boards"][b["board"]] = {"status": b["status"], "postings": b.get("postings"),
                                       "new": 0, "gone_confirmed": 0, "missing_unverified": 0}
        for c in w.claims:
            if c["claim"] == "new" and c["value"].startswith("new_since"):
                s["boards"][c["board"]]["new"] += 1
        for v in w.verdicts:
            k = f"{v['check']}:{v['verdict']}"
            s["checks"][k] = s["checks"].get(k, 0) + 1
            if v["check"] == "C-GONE":
                if v["verdict"] == "fail":
                    s["boards"][v["board"]]["gone_confirmed"] += 1
                elif v["verdict"] == "not run":
                    s["boards"][v["board"]]["missing_unverified"] += 1
    s["total_postings"] = sum(b["postings"] or 0 for b in s["boards"].values() if b["status"] == "ok")
    s["total_new"] = sum(b["new"] for b in s["boards"].values())
    return s


def _jsonl(path):
    data = Path(path).read_bytes()
    if data[:2] == b"\x1f\x8b":
        data = gzip.decompress(data)
    return [json.loads(line) for line in data.decode().splitlines() if line.strip()]


def recount(run_dir):
    """Independent of summary_from_workers: reads only files."""
    run_dir = Path(run_dir)
    rep_boards = json.loads((run_dir / "boards.json").read_text())
    boards = {}
    for b in rep_boards:
        n = None
        if b["status"] == "ok":
            raw = (ROOT.parent / b["raw"]).read_bytes()
            raw = gzip.decompress(raw) if raw[:2] == b"\x1f\x8b" else raw
            n = len(json.loads(raw)["jobs"])
        boards[b["board"]] = {"status": b["status"], "postings": n if b["status"] == "ok" else b.get("postings"),
                              "new": 0, "gone_confirmed": 0, "missing_unverified": 0}
    for c in _jsonl(run_dir / "claims.jsonl.gz"):
        if c["claim"] == "new" and str(c["value"]).startswith("new_since"):
            boards[c["board"]]["new"] += 1
    checks = Counter()
    for v in _jsonl(run_dir / "verdicts.jsonl.gz"):
        checks[f"{v['check']}:{v['verdict']}"] += 1
        if v["check"] == "C-GONE" and v["verdict"] == "fail":
            boards[v["board"]]["gone_confirmed"] += 1
        elif v["check"] == "C-GONE" and v["verdict"] == "not run":
            boards[v["board"]]["missing_unverified"] += 1
    return {"boards": boards, "checks": dict(checks),
            "total_postings": sum(b["postings"] or 0 for b in boards.values() if b["status"] == "ok"),
            "total_new": sum(b["new"] for b in boards.values())}


def c_trace(summary, counted):
    """Every number in the summary must equal the recount. Returns a list of mismatches (empty = pass)."""
    bad = []
    for k in ("total_postings", "total_new"):
        if summary.get(k) != counted.get(k):
            bad.append({"field": k, "summary": summary.get(k), "recount": counted.get(k)})
    for board in sorted(set(summary["boards"]) | set(counted["boards"])):
        a, b = summary["boards"].get(board, {}), counted["boards"].get(board, {})
        for f in ("status", "postings", "new", "gone_confirmed", "missing_unverified"):
            if a.get(f) != b.get(f):
                bad.append({"field": f"{board}.{f}", "summary": a.get(f), "recount": b.get(f)})
    for k in sorted(set(summary["checks"]) | set(counted["checks"])):
        if summary["checks"].get(k, 0) != counted["checks"].get(k, 0):
            bad.append({"field": f"checks.{k}", "summary": summary["checks"].get(k, 0),
                        "recount": counted["checks"].get(k, 0)})
    return bad


def _write_jsonl_gz(path, rows):
    Path(path).write_bytes(gzip.compress("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows).encode(),
                                         mtime=0))


def write(ctx, workers, s0, plant=None):
    run_dir = Path(ctx["run_dir"])
    trace = sorted((e for w in workers for e in w.trace), key=lambda e: e.get("t", 0))
    for w in workers:
        (run_dir / f"trace-{w.wname}.jsonl").write_text("".join(json.dumps(e) + "\n" for e in w.trace))
    (run_dir / "trace.jsonl").write_text("".join(json.dumps(e) + "\n" for e in trace))
    _write_jsonl_gz(run_dir / "claims.jsonl.gz", [c for w in workers for c in w.claims])
    _write_jsonl_gz(run_dir / "verdicts.jsonl.gz", [v for w in workers for v in w.verdicts])
    boards = [b for w in workers for b in w.board_results]
    (run_dir / "boards.json").write_text(json.dumps(boards, indent=1))
    (run_dir / "notes-this-run.json").write_text(json.dumps([n for w in workers for n in w.notes], indent=1,
                                                            ensure_ascii=False))
    summary = summary_from_workers(workers)
    if plant:
        plant(summary)
    counted = recount(run_dir)
    mismatches = c_trace(summary, counted)
    outcomes = [w.outcome for w in workers]
    stopped = [o for o in outcomes if o["stopped"]]
    out_of_step = any(o["memory"] and o["memory"].get("status") == "written" and
                      (not o["notes"] or o["notes"].get("status") != "written") for o in outcomes)
    bad_boards = [b for b in boards if b["status"] != "ok"]
    if any(o["stopped"] and o["stopped"].startswith("error") for o in outcomes):
        exit_status = "error"
    elif any(o["stopped"] and o["stopped"].startswith("budget") for o in outcomes):
        exit_status = "budget_exhausted"
    elif bad_boards or out_of_step or any((o["memory"] or {}).get("status", "").startswith("stopped") for o in outcomes):
        exit_status = "incomplete"
    else:
        exit_status = "finished"
    rep = {"run_id": ctx["run_id"], "kind": ctx["kind"], "day_label": ctx["day_label"], "exit": exit_status,
           "s0": s0, "workers": outcomes, "budget_used": {w.wname: w.used for w in workers},
           "seconds": ctx["elapsed"](), "summary": summary, "c_trace": {"verdict": "fail" if mismatches else "pass",
                                                                       "mismatches": mismatches},
           "memory_notes_out_of_step": out_of_step, "escalations": [
               {"board": b["board"], "status": b["status"], "reason": b.get("reason")} for b in bad_boards],
           "planted": bool(plant)}
    (run_dir / "report.json").write_text(json.dumps(rep, indent=1))
    md = run_dir / ("report.md" if not mismatches else "WITHHELD.md")
    md.write_text(markdown(rep))
    rep["report_md"] = str(md)
    return rep


def markdown(r):
    s = r["summary"]
    if r["c_trace"]["verdict"] == "fail":
        lines = [f"# Report WITHHELD: {r['run_id']}", "",
                 "C-TRACE found the summary disagrees with the recount from the files. The summary is not shown.", "",
                 "| field | summary says | recount says |", "|---|---|---|"]
        lines += [f"| {m['field']} | {m['summary']} | {m['recount']} |" for m in r["c_trace"]["mismatches"]]
        return "\n".join(lines) + "\n"
    kind = "**SEEDED**" if r["kind"] == "seeded" else "live"
    lines = [f"# Report {r['run_id']}", "", f"- Kind: {kind} · day label: {r['day_label']}",
             f"- **Exit: `{r['exit']}`** · {r['seconds']} s · C-TRACE: **{r['c_trace']['verdict']}**",
             f"- Memory read at v{r['s0']['mem_v_read']}, notes at v{r['s0']['notes_v_read']}", ""]
    lines += ["| worker | memory write | notes write | stale rejections | budget used |", "|---|---|---|---|---|"]
    for o in r["workers"]:
        m, n = o["memory"] or {}, o["notes"] or {}
        rej = (m.get("rejections") or []) + (n.get("rejections") or [])
        lines.append(f"| {o['worker']} | {m.get('status')} v{m.get('written')} (read v{m.get('v_read')}, merged onto "
                     f"{m.get('merged_onto')}) | {n.get('status')} v{n.get('written')} | "
                     f"{'; '.join(f'expected v{x['expected']}, found v{x['found']}' for x in rej) or 'none'} | "
                     f"{r['budget_used'][o['worker']]} |")
    lines += ["", "| board | status | postings | new | gone (confirmed) | missing (unverified) |",
              "|---|---|---|---|---|---|"]
    for k, b in s["boards"].items():
        lines.append(f"| {k} | {b['status']} | {b['postings']} | {b['new']} | {b['gone_confirmed']} | "
                     f"{b['missing_unverified']} |")
    lines += ["", f"Total postings {s['total_postings']}, new {s['total_new']}.", "", "| check:verdict | count |",
              "|---|---|"] + [f"| {k} | {v} |" for k, v in sorted(s["checks"].items())]
    if r["escalations"]:
        lines += ["", "## Escalated to Riya", ""] + [f"- `{e['board']}`: {e['status']}: {e['reason']}"
                                                      for e in r["escalations"]]
    return "\n".join(lines) + "\n"
