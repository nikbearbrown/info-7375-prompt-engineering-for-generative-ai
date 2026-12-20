#!/usr/bin/env python3
"""Waypoint eval: rules planner vs Claude agent vs one-shot baseline, scored by the same plain-code checks.

Run from the repo root:
  backend/.venv/bin/python eval/run_eval.py dev                    # all systems, all dev cases
  backend/.venv/bin/python eval/run_eval.py heldout                # once, after dev (see eval/heldout/SEAL.md)
  backend/.venv/bin/python eval/run_eval.py dev --systems rules    # free: no Claude calls
  backend/.venv/bin/python eval/run_eval.py dev --only bos-lax

Live data for each case is gathered once and kept in eval/<set>/snapshots/ (gitignored), so reruns score the
systems on the same inputs. Results go to eval/<set>/results/<UTC time>.json and .md.
"""
import argparse
import gzip
import json
import sys
import time
from collections import Counter
from datetime import date, datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))

from waypoint import baseline  # noqa: E402
from waypoint.budget import compute  # noqa: E402
from waypoint.config import load_env  # noqa: E402
from waypoint.diff import diff_plans  # noqa: E402
from waypoint.edit import check_edit  # noqa: E402
from waypoint.planner import (build_plan, choose_mode, day_window, event_block, rules_relax,  # noqa: E402
                              rules_selection, trip_dates)
from waypoint.timeutil import minutes  # noqa: E402
from waypoint.tripdata import gather  # noqa: E402
from waypoint.validator import validate  # noqa: E402

# USD per million input / output tokens (Claude API model reference, read 2026-12-10). Haiku's rate is for prompts
# up to 100K tokens; every call in these runs is assumed to be under that (totals are recorded, not per call).
PRICES = {"claude-haiku-5-5": (0.10, 0.50), "claude-sonnet-5-5": (2.0, 10.0), "claude-opus-5-5": (4.0, 20.0)}


def usd(usage):
    if not usage:
        return 0.0
    i, o = PRICES.get(usage.get("model"), (0, 0))
    return round((usage.get("input_tokens", 0) * i + usage.get("output_tokens", 0) * o) / 1e6, 4)


# ---------- data ----------

def snapshot(set_dir, case, fresh):
    path = set_dir / "snapshots" / f"{case['id']}.json.gz"
    if path.exists() and not fresh:
        return json.loads(gzip.decompress(path.read_bytes())), True
    data = gather(case["trip"])
    path.parent.mkdir(exist_ok=True)
    path.write_bytes(gzip.compress(json.dumps(data, ensure_ascii=False).encode()))
    return json.loads(json.dumps(data)), False  # score on exactly what a rerun would load


# ---------- scoring ----------

def score_plan(data, plan, stated=None):
    trip, dates = data["trip"], trip_dates(data["trip"])
    mode = plan["transport"]["mode"]
    issues = validate(plan, trip)
    errs = Counter(i["code"] for i in issues if i["level"] == "error")
    outside, empty = 0, 0
    for i, d in enumerate(plan["days"]):
        lo, hi = day_window(data, i, len(dates), mode)
        if minutes(lo) < minutes(hi) and not d["blocks"] and not d.get("travel_note"):
            empty += 1
        outside += sum(1 for b in d["blocks"] if minutes(b["start"]) < minutes(lo) or minutes(b["end"]) > minutes(hi))
    fit, used = [], set()
    for i, dd in enumerate(dates):
        ev = event_block(data, dd, day_window(data, i, len(dates), mode), used)
        if ev:
            fit.append(ev["place_id"])
    scheduled = {b["place_id"] for d in plan["days"] for b in d["blocks"]}
    b = compute(plan, trip)
    out = {"stops": sum(len(d["blocks"]) for d in plan["days"]), "error_count": sum(errs.values()), "errors": dict(errs),
           "outside_day_window": outside, "empty_days": empty,
           "notable_events_fit": len(fit), "notable_events_scheduled": len([e for e in fit if e in scheduled]),
           "known_total_usd": b["total"], "budget_usd": b["budget"], "over_budget": b["total"] > b["budget"],
           "unpriced_items": sum(1 for i in issues if i["code"] == "price_unavailable")}
    if stated is not None:  # baseline only: prices it wrote vs the sourced ones
        by_id = {p["id"]: p for p in data["places"]}
        invented = mismatched = 0
        for pid, v in stated.items():
            p = by_id.get(pid)
            src = p["price"]["usd"] if p and p.get("price") else None
            if src is None:
                invented += 1
            elif isinstance(v, (int, float)) and abs(v - src) > max(1.0, 0.1 * src):
                mismatched += 1
        out.update(stated_prices=len(stated), invented_prices=invented, mismatched_prices=mismatched)
    return out


def score_edit(data, base, new, day):
    issues = check_edit(base, new, day, data["trip"])
    errs = Counter(i["code"] for i in issues if i["level"] == "error")
    d = diff_plans(base, new)
    before = next(x for x in base["days"] if x["day"] == day)["blocks"]
    after = next(x for x in new["days"] if x["day"] == day)["blocks"]
    busy = lambda bl: sum(minutes(b["end"]) - minutes(b["start"]) for b in bl)
    return {"changed_days": d["changed_days"], "shared_changed": list(d["shared"]),
            "only_target_day_changed": set(d["changed_days"]) <= {day} and not d["shared"],
            "error_count": sum(errs.values()), "errors": dict(errs),
            "stops_before": len(before), "stops_after": len(after),
            "busy_min_before": busy(before), "busy_min_after": busy(after),
            "more_relaxed": busy(after) < busy(before) or len(after) < len(before)}


def edit_day(plan):
    days = {d["day"]: d for d in plan["days"]}
    if len(days.get(2, {}).get("blocks", [])) >= 2:
        return 2
    return max(plan["days"], key=lambda d: len(d["blocks"]))["day"]


# ---------- systems ----------

def run_system(name, data, base, day, request):
    rec = {"system": name}
    t0 = time.time()
    try:
        if name == "rules":
            plan = base
            rec["plan_status"], rec["plan"] = "done", score_plan(data, plan)
            new = rules_relax(data, base, day)
            rec["edit_status"], rec["edit"] = "done", score_edit(data, base, new, day)
            rec["usage"] = None
        elif name == "agent":
            from waypoint.claude_agent import Agent
            a = Agent(data)
            r = a.plan()
            rec["plan_status"], rec["plan_trace"] = r["status"], [t.get("status") for t in a.trace]
            rec["plan"] = score_plan(data, r["plan"]) if r.get("plan") else None
            usage = dict(a.usage)
            e = Agent(data)
            r2 = e.edit(base, day, request)
            rec["edit_status"], rec["edit_trace"] = r2["status"], [t.get("status") for t in e.trace]
            rec["edit"] = score_edit(data, base, r2["plan"], day) if r2.get("plan") else None
            for k in ("calls", "input_tokens", "output_tokens"):
                usage[k] = usage.get(k, 0) + e.usage.get(k, 0)
            rec["usage"] = usage
        elif name == "baseline":
            r = baseline.plan(data)
            rec["plan_status"], rec["shape_errors"] = r["status"], r.get("shape_errors")
            rec["plan"] = None
            if r["selection"]:
                p = build_plan(data, r["selection"], "baseline")
                rec["plan"] = score_plan(data, p, r["stated"])
                rec["plan"]["stated_total_usd"] = r.get("stated_total")
            r2 = baseline.edit(data, base, day, request)
            rec["edit_status"] = r2["status"]
            rec["edit"] = score_edit(data, base, build_plan(data, r2["selection"], "baseline"), day) if r2["selection"] else None
            usage = dict(r["usage"])
            for k in ("calls", "input_tokens", "output_tokens"):
                usage[k] += r2["usage"][k]
            rec["usage"] = usage
    except Exception as ex:  # a crash is a result, not a reason to stop the eval
        rec["crash"] = f"{type(ex).__name__}: {ex}"
    rec["seconds"] = round(time.time() - t0, 1)
    rec["usd"] = usd(rec.get("usage"))
    return rec


# ---------- report ----------

def summarize(results, systems):
    rows = []
    for s in systems:
        recs = [r for c in results for r in c["systems"] if r["system"] == s]
        plans = [r["plan"] for r in recs if r.get("plan")]
        edits = [r["edit"] for r in recs if r.get("edit")]
        n = len(recs)
        rows.append({
            "system": s, "cases": n,
            "plan_done": sum(1 for r in recs if r.get("plan_status") == "done"),
            "plans_with_0_errors": sum(1 for p in plans if p["error_count"] == 0),
            "plan_errors_total": sum(p["error_count"] for p in plans),
            "outside_day_window": sum(p["outside_day_window"] for p in plans),
            "notable_scheduled/fit": f"{sum(p['notable_events_scheduled'] for p in plans)}/{sum(p['notable_events_fit'] for p in plans)}",
            "over_budget": sum(1 for p in plans if p["over_budget"]),
            "invented_prices": sum(p.get("invented_prices", 0) for p in plans),
            "edit_done": sum(1 for r in recs if r.get("edit_status") == "done"),
            "edit_only_target_day": sum(1 for e in edits if e["only_target_day_changed"]),
            "edit_0_errors": sum(1 for e in edits if e["error_count"] == 0),
            "edit_more_relaxed": sum(1 for e in edits if e["more_relaxed"]),
            "crashes": sum(1 for r in recs if r.get("crash")),
            "usd": round(sum(r["usd"] for r in recs), 4),
        })
    return rows


def markdown(set_name, stamp, results, rows, model):
    keys = list(rows[0].keys())
    lines = [f"# Eval results: {set_name} ({stamp})", "",
             f"Model for agent and baseline: `{model}`. Costs are computed from token counts at list prices, not read from a bill.",
             "Every number below comes from plain-code checks (validator, edit checker, budget), not from a model's opinion.", "",
             "| " + " | ".join(keys) + " |", "|" + "---|" * len(keys)]
    lines += ["| " + " | ".join(str(r[k]) for k in keys) + " |" for r in rows]
    lines += ["", "## Per case", ""]
    for c in results:
        lines.append(f"### {c['id']} (edit day {c['edit_day']})" + (" — data from snapshot" if c["from_snapshot"] else ""))
        if c.get("gather_errors"):
            lines.append("Missing parts: " + "; ".join(c["gather_errors"]))
        for r in c["systems"]:
            p, e = r.get("plan") or {}, r.get("edit") or {}
            lines.append(f"- **{r['system']}**: plan {r.get('plan_status')}, {p.get('stops', '-')} stops, "
                         f"errors {p.get('errors', '-')}, outside window {p.get('outside_day_window', '-')}, "
                         f"notable {p.get('notable_events_scheduled', '-')}/{p.get('notable_events_fit', '-')}, "
                         f"known ${p.get('known_total_usd', '-')} of ${p.get('budget_usd', '-')}"
                         + (f", stated prices {p.get('stated_prices')} (invented {p.get('invented_prices')}, "
                            f"off by >10% {p.get('mismatched_prices')}), stated total ${p.get('stated_total_usd')}"
                            if "stated_prices" in p else "")
                         + f" · edit {r.get('edit_status')}: changed days {e.get('changed_days', '-')}, "
                           f"errors {e.get('errors', '-')}, stops {e.get('stops_before', '-')}→{e.get('stops_after', '-')}"
                         + (f" · CRASH {r['crash']}" if r.get("crash") else "")
                         + f" · {r['seconds']} s, ${r['usd']}")
        lines.append("")
    return "\n".join(lines)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("set", choices=["dev", "heldout"])
    ap.add_argument("--systems", default="rules,agent,baseline")
    ap.add_argument("--only")
    ap.add_argument("--fresh", action="store_true", help="re-gather live data instead of using snapshots")
    args = ap.parse_args()
    load_env()
    from waypoint.claude_agent import model_id
    systems = args.systems.split(",")
    set_dir = ROOT / "eval" / args.set
    cases = json.loads((set_dir / "cases.json").read_text())["cases"]
    if args.only:
        cases = [c for c in cases if c["id"] == args.only]
    stamp = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H%MZ")
    results = []
    for case in cases:
        print(f"[{case['id']}] gathering…", flush=True)
        data, cached = snapshot(set_dir, case, args.fresh)
        base = build_plan(data, rules_selection(data), "rules")
        day = edit_day(base)
        request = f"make day {day} more relaxed"
        c = {"id": case["id"], "trip": case["trip"], "edit_day": day, "from_snapshot": cached,
             "gather_errors": [f"{e.get('part')}: {e.get('kind') or e.get('message', '')}" for e in data.get("errors", [])],
             "systems": []}
        for s in systems:
            print(f"[{case['id']}] {s}…", flush=True)
            r = run_system(s, data, base, day, request)
            c["systems"].append(r)
            print(f"[{case['id']}] {s}: plan {r.get('plan_status')} edit {r.get('edit_status')} ${r['usd']}"
                  + (f" CRASH {r['crash']}" if r.get("crash") else ""), flush=True)
        results.append(c)
    rows = summarize(results, systems)
    out = set_dir / "results"
    out.mkdir(exist_ok=True)
    (out / f"{stamp}.json").write_text(json.dumps({"set": args.set, "stamp": stamp, "model": model_id(),
                                                   "summary": rows, "cases": results}, indent=1, ensure_ascii=False))
    (out / f"{stamp}.md").write_text(markdown(args.set, stamp, results, rows, model_id()))
    print(json.dumps(rows, indent=1))
    print(f"wrote {out / (stamp + '.md')}")


if __name__ == "__main__":
    main()
