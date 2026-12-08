"""Run the frozen evaluation set through filter v1.2 and the gate, and compare with Atharva's labels.

    python3 evaluate.py            replay clock: each case judged as of the saved 2026-11-30 fetch (the default)
    python3 evaluate.py --today    the same cases judged at today's date, when every 24-hour window has passed

- **It refuses to run until `eval/labels.md` is complete and frozen:** every case has offer, refuse, or
  defer, and the "Frozen by" line is filled.
- **It records the labels file's SHA-256,** so a later edit to the labels shows.
- **Offline:** no network. Each case's board context (present, absent, suspect, a 404) comes from the case
  itself, and every constructed context is labeled constructed.
- **Writes** runs/<UTC>_eval/eval.json and eval.md.
- **Reports the skip rates separately,** each with its numerator and denominator (APPROVAL.md s6):
  - the filter's rejected / evaluated
  - the gate's refused / evaluated
  - deferrals and offers, which are never counted as skips
"""
import json
import os
import re
import sys

import checks
import filter as F
import gate
from policy import Policy
from tracing import Trace, TracingTools

HERE = os.path.dirname(os.path.abspath(__file__))
LABELS = ("offer", "refuse", "defer")


class LabelsNotFrozen(Exception):
    pass


def read_labels(text):
    rows = {}
    for line in text.splitlines():
        m = re.match(r"^\|\s*([RC]\d\d)\s*\|\s*([^|]*?)\s*\|\s*([^|]*?)\s*\|\s*$", line)
        if m:
            rows[m.group(1)] = {"expected": m.group(2).strip().lower(), "reason": m.group(3).strip()}
    frozen = re.search(r"^Frozen by:[ \t]*(\S.*?)[ \t]*$", text, re.M)
    return rows, (frozen.group(1) if frozen else "")


def check_frozen(rows, frozen_by, case_ids):
    problems = [f"{c}: no label" for c in case_ids if c not in rows]
    problems += [f"{c}: {r['expected']!r} is not offer, refuse, or defer" for c, r in rows.items() if r["expected"] not in LABELS]
    problems += [f"{c}: no reason" for c, r in rows.items() if not r["reason"]]
    if not frozen_by:
        problems.append("the 'Frozen by' line is empty")
    if problems:
        raise LabelsNotFrozen("labels are not complete and frozen: " + "; ".join(problems))


def context_for(case):
    """The board context each case stands for. Constructed contexts say so."""
    ctx = {"board_status": "ok", "present": True, "liveness": None, "constructed_context": None}
    if case["case"] == "R15" or "later_board_response" in case and "omits" in case.get("change", ""):
        ctx["present"] = False
    if case.get("liveness_fixture"):
        ctx["liveness"] = case["liveness_fixture"]["status"]
        ctx["constructed_context"] = "a saved 404 fixture"
    if "empty" in case.get("later_board_response", ""):
        ctx["board_status"] = "suspect"
        ctx["constructed_context"] = "an empty board response"
    if case["case"] == "C04":
        ctx["constructed_context"] = "a later board response without this id"
    return ctx


def run_case(case, clock="replay", today=None):
    """clock 'replay' judges the case at its replay_clock_utc (the saved fetch); 'today' at today's date."""
    p = dict(case["posting"])
    system, token, _ = case["key"].split("#")[0].split("/", 2)
    p["board"], p["key"] = f"{system}/{token}", case["key"]
    v = F.evaluate(p, gate.FILTER_VERSION)
    ctx = context_for(case)
    ctx["c1"] = "pass" if ctx["present"] else None
    ctx["c3"] = checks.c3_quotes([p], {})
    a = gate.assess(p, v, ctx)
    at = gate.parse_iso(case["replay_clock_utc"]) if clock == "replay" else today
    expires = gate.parse_iso(case["fetched_utc"]) + gate.dt.timedelta(hours=gate.EXPIRY_HOURS)
    if at >= expires:  # APPROVAL.md s1: an expired proposal can't be offered; a new proposal is needed
        a["output"] = "refuse"
        a["reasons"] = a["reasons"] + [f"expired at {gate.iso(expires)} (judged at {gate.iso(at)}): a new proposal is needed"]
    js4 = case.get("filter_v1_2_on_2026_11_30")
    agrees = None if not isinstance(js4, dict) else js4["verdict"] == v["verdict"] and js4["score"] == v["score"]
    return {"case": case["case"], "kind": case["kind"], "title": p["title"], "key": case["key"],
            "filter": {"verdict": v["verdict"], "score": v["score"], "rejected_by": v["rejected_by"]},
            "fetched_utc": case["fetched_utc"], "judged_at_utc": gate.iso(at), "expires_utc": gate.iso(expires),
            "filter_matches_js4_record": agrees, "context": {k: ctx[k] for k in ("board_status", "present", "liveness", "constructed_context")},
            "gate_output": a["output"], "gate_rules_alone": a["gate_rules_alone"], "reasons": a["reasons"],
            "escalate": a["escalate"], "sponsorship": a["labels"]["sponsorship"], "location": a["labels"]["location"],
            "pay": a["labels"]["pay"]}


def evaluate(tools, now=gate.utc_now, clock="replay"):
    cases = json.loads(tools.read_text("eval/cases.json"))
    labels_text = tools.read_text("eval/labels.md")
    rows, frozen_by = read_labels(labels_text)
    check_frozen(rows, frozen_by, [c["case"] for c in cases])
    results = [run_case(c, clock, now()) for c in cases]
    for r in results:
        r["expected"], r["expected_reason"] = rows[r["case"]]["expected"], rows[r["case"]]["reason"]
        r["match"] = r["gate_output"] == r["expected"]
    n = len(results)
    rates = {"filter": {"rejected": sum(r["filter"]["verdict"] == "reject" for r in results), "evaluated": n},
             "gate": {"refused": sum(r["gate_output"] == "refuse" for r in results), "evaluated": n,
                      "deferred": sum(r["gate_output"] == "defer" for r in results),
                      "offered": sum(r["gate_output"] == "offer" for r in results)},
             "gate_rules_alone": {"refused": sum(r["gate_rules_alone"] == "refuse" for r in results), "evaluated": n,
                                  "deferred": sum(r["gate_rules_alone"] == "defer" for r in results),
                                  "offered": sum(r["gate_rules_alone"] == "offer" for r in results)},
             "matches_labels": {"matched": sum(r["match"] for r in results), "cases": n}}
    t = now()
    run_dir = f"runs/{t.strftime('%Y-%m-%dT%H%M%SZ')}_eval" + ("" if clock == "replay" else "_today")
    tools.make_run_dir(run_dir)
    out = {"run": run_dir, "clock": clock, "labels_sha256": gate.sha256(labels_text.encode("utf-8")), "frozen_by": frozen_by,
           "gate_version": gate.GATE_VERSION, "filter_version": gate.FILTER_VERSION, "rates": rates, "results": results}
    tools.write_text(f"{run_dir}/eval.json", json.dumps(out, indent=1, sort_keys=True, ensure_ascii=False))
    tools.write_text(f"{run_dir}/eval.md", render(out))
    return out


def pct(a, b):
    return f"{a} / {b} ({a / b:.0%})" if b else f"{a} / 0"


def render(out):
    r = out["rates"]
    lines = [f"# Gate evaluation, {out['run']}", "",
             f"- **Labels:** `eval/labels.md`, frozen by {out['frozen_by']}, sha256 `{out['labels_sha256']}`",
             f"- **Versions:** gate v{out['gate_version']}, filter v{out['filter_version']}",
             f"- **Clock:** {out['clock']}" + (" (each case judged as of its saved 2026-11-30 fetch; the labels assume this clock)"
                                                if out['clock'] == 'replay' else " (judged at today's date: every window has expired)"), "",
             "| Rate | Value |", "|---|---|",
             f"| Filter rejected / evaluated | {pct(r['filter']['rejected'], r['filter']['evaluated'])} |",
             f"| Gate refused / evaluated | {pct(r['gate']['refused'], r['gate']['evaluated'])} |",
             f"| Gate deferred (not a skip) | {r['gate']['deferred']} |",
             f"| Gate offered | {r['gate']['offered']} |",
             f"| Gate rules alone, ignoring the filter: refused / deferred / offered | "
             f"{r['gate_rules_alone']['refused']} / {r['gate_rules_alone']['deferred']} / {r['gate_rules_alone']['offered']} of {r['gate_rules_alone']['evaluated']} |",
             f"| Gate output matches Atharva's label | {pct(r['matches_labels']['matched'], r['matches_labels']['cases'])} |", "",
             "| Case | Kind | Posting | Filter | Gate | Gate rules alone | Expected (Atharva) | Match | Reasons |",
             "|---|---|---|---|---|---|---|---|---|"]
    for x in out["results"]:
        f = x["filter"]
        fv = f"{f['verdict']} {f['score']}" + (f" ({', '.join(f['rejected_by'])})" if f["rejected_by"] else "")
        lines.append(f"| {x['case']} | {x['kind']} | {x['title']} | {fv} | **{x['gate_output']}** | {x['gate_rules_alone']} | "
                     f"{x['expected']} | {'yes' if x['match'] else '**NO**'} | {'; '.join(x['reasons']) or '—'} |")
    misses = [x for x in out["results"] if not x["match"]]
    lines += ["", "## Where the gate and the labels disagree", ""]
    lines += [f"- **{x['case']}** ({x['title']}): gate **{x['gate_output']}**, label **{x['expected']}**. "
              f"Label reason: {x['expected_reason']}" for x in misses] or ["None."]
    lines += ["", "## Filter verdicts recomputed against JS4's record (real cases)", ""]
    lines += [f"- {x['case']}: {'agrees' if x['filter_matches_js4_record'] else 'DIFFERS'}"
              for x in out["results"] if x["filter_matches_js4_record"] is not None]
    return "\n".join(lines) + "\n"


def main():
    tools = TracingTools(Policy(root=HERE), Trace())
    try:
        out = evaluate(tools, clock="today" if "--today" in sys.argv[1:] else "replay")
    except LabelsNotFrozen as e:
        print(f"evaluate: {e}")
        return 1
    print(json.dumps({"run": out["run"], "rates": out["rates"]}, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
