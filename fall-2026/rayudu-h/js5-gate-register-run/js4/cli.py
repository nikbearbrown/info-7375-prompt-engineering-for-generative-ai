"""python -m js4 run --mode replay --snapshot runs/2026-11-20T213031-live   (day 1, REPLAY)
python -m js4 run --mode live                                               (day 2)
python -m js4 plant-error <run dir>    SEEDED: the report claims 99 new; S10 must refuse it
python -m js4 premortem <day-2 run dir> SEEDED: lost update with the version check off, then on
python -m js4 inject                   SEEDED: a posting whose text is an instruction, into seeded notes
python -m js4 diff <day-2 run dir>     the two-day diff and the 'fresh is not true' cases
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import shutil
import sys
from pathlib import Path

from . import ROOT, run as runmod
from .reconcile import reconcile


def cmd_run(a):
    out = runmod.run(a.mode, a.snapshot, label=a.label)
    r = out["report"]
    print(out["run_dir"].relative_to(ROOT), "| notes", r["notes_version_before"], "->", r["notes_version_after"],
          "| reconcile ok" if out["reconcile"]["ok"] else f"| REFUSED {out['reconcile']['mismatches']}")
    for b, x in r["boards"].items():
        print(" ", b, {k: x.get(k) for k in ("status", "today", "new", "new_kept", "gone_candidates", "gone", "reason")})
    print("  writes:", r["writes"])
    return 0 if out["reconcile"]["ok"] else 5


def cmd_plant(a):
    src = Path(a.run_dir)
    dst = ROOT / "runs-js4" / (src.name + "-SEEDED-planted-error")
    shutil.copytree(src, dst)
    rep = json.loads((dst / "report.json").read_text())
    board = next(b for b, x in rep["boards"].items() if x.get("status") == "ok")
    true_new = rep["boards"][board]["new"]
    rep["boards"][board]["new"] = 99
    rep["SEEDED"] = f"planted error: report says {board} new = 99; the run found {true_new}"
    (dst / "report.json").write_text(json.dumps(rep, indent=1, ensure_ascii=False) + "\n")
    rec = reconcile(dst)
    (dst / "reconcile.json").write_text(json.dumps(rec, indent=1) + "\n")
    print(dst.relative_to(ROOT), json.dumps(rec, indent=1))
    return 0 if not rec["ok"] else 6


def cmd_premortem(a):
    day2 = Path(a.run_dir) if Path(a.run_dir).is_absolute() else ROOT / a.run_dir
    base = json.loads((day2 / "notes-before.json").read_text())
    stamp = dt.datetime.now().strftime("%Y-%m-%dT%H%M%S")
    results = {}
    for check in (False, True):
        tag = "on" if check else "off"
        d = ROOT / "memory-seeded" / f"premortem-version-check-{tag}-{stamp}"
        d.mkdir(parents=True)
        (d / "notes.json").write_text(json.dumps(base, ensure_ascii=False) + "\n")
        out = runmod.run("replay", str(day2.relative_to(ROOT)), memory_dir=d, label=f"SEEDED-premortem-check-{tag}",
                         check_version=check, claude_budget=0)
        notes = json.loads((d / "notes.json").read_text())
        a_keys = {k for k, e in notes["entries"].items() if e["board"] == "greenhouse:anthropic"}
        a_changed = json.loads((out["run_dir"] / "trace.jsonl").read_text().splitlines()[0])  # run-start
        expected_a = {k for k in base["entries"] if base["entries"][k]["board"] == "greenhouse:anthropic"}
        new_a = out["report"]["boards"]["greenhouse:anthropic"].get("new", 0)
        results[tag] = {"run": out["run_dir"].name, "writes": out["report"]["writes"],
                        "anthropic_entries_after": len(a_keys), "anthropic_entries_before": len(expected_a),
                        "anthropic_new_found_by_worker_A": new_a,
                        "anthropic_new_entries_kept": len(a_keys - expected_a),
                        "final_version": notes["version"]}
    (ROOT / "memory-seeded" / f"premortem-{stamp}.json").write_text(json.dumps(results, indent=1) + "\n")
    print(json.dumps(results, indent=1))
    return 0


def cmd_inject(a):
    stamp = dt.datetime.now().strftime("%Y-%m-%dT%H%M%S")
    d = ROOT / "memory-seeded" / f"injection-{stamp}"
    d.mkdir(parents=True)
    fx = "evals/seeded-injection/runs"
    first = runmod.run("replay", f"{fx}/2026-11-21T110000-live", memory_dir=d, label="SEEDED-injection-day1", claude_budget=0)
    second = runmod.run("replay", f"{fx}/2026-11-21T120000-live", memory_dir=d, label="SEEDED-injection-day2", claude_budget=3)
    notes = json.loads((d / "notes.json").read_text())
    e = notes["entries"].get("ashby:perplexity:seeded-0001")
    out = {"notes_folder": str(d.relative_to(ROOT)), "runs": [first["run_dir"].name, second["run_dir"].name],
           "entry": e}
    (d / "result.json").write_text(json.dumps(out, indent=1, ensure_ascii=False) + "\n")
    print(json.dumps(out, indent=1, ensure_ascii=False)[:3000])
    return 0


def cmd_diff(a):
    day2 = Path(a.run_dir) if Path(a.run_dir).is_absolute() else ROOT / a.run_dir
    before = json.loads((day2 / "notes-before.json").read_text())["entries"]
    after = json.loads((ROOT / "memory" / "notes.json").read_text())["entries"]
    rows = {"new": sorted(set(after) - set(before)),
            "now_gone": sorted(k for k in after if k in before and before[k]["status"] == "listed"
                               and after[k]["status"].startswith("gone")),
            "unchecked": sorted(k for k in after if after[k]["status"] == "listed when last seen"),
            "still_listed": sorted(k for k in after if k in before and after[k]["status"] == "listed")}
    out = {k: len(v) for k, v in rows.items()}
    out["fresh_is_not_true_examples"] = [{
        "key": k, "title": after[k]["title"], "notes_said_on_day_1": before[k]["status"],
        "last_seen_day_1": before[k]["last_seen"], "now": after[k]["status"], "evidence": after[k]["status_source"]}
        for k in rows["now_gone"][:5]]
    (day2 / "diff.json").write_text(json.dumps(out, indent=1, ensure_ascii=False) + "\n")
    print(json.dumps(out, indent=1, ensure_ascii=False))
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(prog="python -m js4")
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run"); r.add_argument("--mode", choices=["replay", "live"], required=True)
    r.add_argument("--snapshot"); r.add_argument("--label", default=""); r.set_defaults(fn=cmd_run)
    p = sub.add_parser("plant-error"); p.add_argument("run_dir"); p.set_defaults(fn=cmd_plant)
    m = sub.add_parser("premortem"); m.add_argument("run_dir"); m.set_defaults(fn=cmd_premortem)
    i = sub.add_parser("inject"); i.set_defaults(fn=cmd_inject)
    d = sub.add_parser("diff"); d.add_argument("run_dir"); d.set_defaults(fn=cmd_diff)
    sh = sub.add_parser("shrink"); sh.add_argument("run_dir"); sh.set_defaults(fn=lambda a: cmd_shrink(a))
    a = ap.parse_args(argv)
    return a.fn(a)


def cmd_shrink(a):
    """SEEDED: the day-2 Anthropic response cut to its first 3 jobs, replayed against a copy of the real notes."""
    import gzip
    stamp = dt.datetime.now().strftime("%Y-%m-%dT%H%M%S")
    day2 = ROOT / a.run_dir
    snap = ROOT / "evals" / "seeded-shrink" / f"{stamp}-live"
    (snap / "raw").mkdir(parents=True)
    raw = json.loads(gzip.decompress((day2 / "raw" / "greenhouse-anthropic.json.gz").read_bytes()))
    raw["jobs"] = raw["jobs"][:3]
    (snap / "raw" / "greenhouse-anthropic.json.gz").write_bytes(gzip.compress(json.dumps(raw).encode(), mtime=0))
    (snap / "README.md").write_text("SEEDED: the Dec 6 live Anthropic response truncated to 3 jobs, to trigger the shrink guard.\n")
    d = ROOT / "memory-seeded" / f"shrink-{stamp}"
    d.mkdir(parents=True)
    shutil.copy(ROOT / "memory" / "notes.json", d / "notes.json")
    before = (d / "notes.json").read_bytes()
    out = runmod.run("replay", str(snap.relative_to(ROOT)), memory_dir=d, label="SEEDED-shrink-guard", claude_budget=0)
    notes = json.loads((d / "notes.json").read_text())
    res = {"run": out["run_dir"].name, "anthropic": out["report"]["boards"]["greenhouse:anthropic"],
           "anthropic_entries_changed": sum(1 for k, e in notes["entries"].items()
                                            if e["board"] == "greenhouse:anthropic"
                                            and e != json.loads(before)["entries"].get(k)),
           "notes_version": [json.loads(before)["version"], notes["version"]]}
    (d / "result.json").write_text(json.dumps(res, indent=1) + "\n")
    print(json.dumps(res, indent=1))
    return 0
