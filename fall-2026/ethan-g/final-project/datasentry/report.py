"""The run report (step 10): every run and every result, built only from recorded files.

    .venv/bin/python -m datasentry.report      # writes results/run-report.md

CONTRACT.md section 15: never "report a number that isn't in a recorded file". So every row names the files it was read
from, every number in it appears in one of them (tests/test_report.py checks this), and there are no totals or other
computed numbers. Every run folder is listed, interrupted ones too. What the numbers mean is for the write-up.
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RUNS, APPROVED = ROOT / "runs", ROOT / "approved"
OUT = ROOT / "results" / "run-report.md"
RECALL = ROOT / "results" / "2026-12-17-retrieval-v2" / "recall-v1-v2.json"
FAILURES = ROOT / "eval" / "failures" / "summary.json"
DASH = "–"


def _rel(p):
    return str(Path(p).relative_to(ROOT))


def _json(p):
    return json.loads(Path(p).read_text())


def _short(text, n=170):
    text = " ".join(str(text).split())
    return text if len(text) <= n else text[:n - 1] + "…"


def _gate_log():
    f = APPROVED / "gate-log.jsonl"
    return [json.loads(l) for l in f.read_text().splitlines() if l.strip()] if f.exists() else []


def _runs():
    return sorted(d for d in RUNS.iterdir() if (d / "state.json").exists())


def _final(st):
    return st["rounds"][-1] if st.get("rounds") else None


def _live_row(d, st, log):
    src = [_rel(d / "state.json")]
    last = _final(st)
    dev = DASH if not last or not last.get("caught") else \
        "; ".join(f"seed {k}: {v}" for k, v in last["caught"].items())
    flagged = DASH if not last or last.get("clean_rows_flagged") is None else last["clean_rows_flagged"]
    oct_cell = DASH
    hs = next(iter(sorted(d.glob("heldout-yellow-2026-10*.json"))), d / "heldout-yellow-2026-10.json")
    exp = d / "experiment-october.json"          # the no-categories experiment, scored after its run for comparison
    if hs.exists():
        h = _json(hs)
        oct_cell = f"{h['caught']}/{h['total']} caught; good rows flagged: {h['clean']['flagged_rows']}"
        src.append(_rel(hs))
    elif exp.exists():
        h = _json(exp)
        oct_cell = f"{h['caught']}/{h['total']} caught; good rows flagged: {h['clean']['flagged_rows']} " \
                   f"(scored after the run, for comparison)"
        src.append(_rel(exp))
    decisions = [r for r in log if r["run_id"] == d.name]
    gate = "; ".join(r["decision"] + ("; yellow October influenced: yes" if r.get("yellow_october_influenced") else "")
                     for r in decisions) or DASH
    if decisions:
        src.append(_rel(APPROVED / "gate-log.jsonl"))
    return {"cells": [d.name, st.get("version", 1), st.get("table", "yellow"), _short(st["stop_reason"]), st["usage"]["model_calls"],
                      last["round"] if last else DASH, dev, flagged, oct_cell, gate], "sources": src}


def build():
    log = _gate_log()
    live, extras, fixtures, interrupted = [], [], [], []
    for d in _runs():
        st = _json(d / "state.json")
        src = [_rel(d / "state.json")]
        if not st.get("stop_reason"):
            interrupted.append({"cells": [d.name, st.get("table", "yellow"),
                                          "interrupted: no stop reason recorded (see the commit that added it)",
                                          st["usage"]["model_calls"]], "sources": src})
        elif st.get("mode") == "extras":
            rec = APPROVED / st["for_approval"] / f"extras-{st['set']}.json"
            r = _json(rec)
            res = f"{r['caught']}/{r['total']} caught; clean copy {'passes' if r['clean']['pass'] else 'fails'} " \
                  f"(good rows flagged: {r['clean']['flagged_rows']})" if "caught" in r else r["extras"]
            extras.append({"cells": [d.name, st["set"], res, st["usage"]["model_calls"]],
                           "sources": src + [_rel(rec)]})
        elif st.get("mode") == "fixture":
            fixtures.append({"cells": [d.name, st.get("replayed_from") or DASH, _short(st["stop_reason"])],
                             "sources": src})
        else:
            live.append(_live_row(d, st, log))

    after = []
    for appr in sorted(p for p in APPROVED.iterdir() if p.is_dir()) if APPROVED.exists() else []:
        for f in sorted(appr.glob("heldout-*.json")):
            r = _json(f)
            after.append({"cells": [f"{r['set']['name']} (approved checks)", f"{r['caught']}/{r['total']} caught",
                                    f"good rows flagged: {r['clean']['flagged_rows']}",
                                    f"scored {r['scored']}"], "sources": [_rel(f)]})
        for f in sorted(appr.glob("diagnosis-*.json")):
            r = _json(f)
            for fl in r["flagged"]:
                rules = "; ".join(f"{x['column']} {x['check']} (value {x['value']})" for x in fl["rules"])
                v = fl["values"]
                after.append({"cells": [f"{r['set']} diagnosis (after the score, not a new score)",
                                        f"row {fl['row']}", rules,
                                        ", ".join(f"{k} {v[k]}" for k in v)], "sources": [_rel(f)]})
        for f in sorted(appr.glob("extras-*.json")):
            r = _json(f)
            res = f"{r['caught']}/{r['total']} caught" if "caught" in r else r["extras"]
            clean = f"good rows flagged: {r['clean']['flagged_rows']}" if "clean" in r else DASH
            after.append({"cells": [f"{r['set']} extras ({r['label']})", res, clean, f"proposed {r['proposed']}"],
                          "sources": [_rel(f)]})

    gates = [{"cells": [r["run_id"], r.get("version", 1), r["decision"], _short(r["reason"]),
                        {True: "yes", False: "no", None: "not asked"}[r.get("yellow_october_influenced")], r["time"]],
              "sources": [_rel(APPROVED / "gate-log.jsonl")]} for r in log]

    fails = []
    for c in _json(FAILURES)["cases"]:
        src = [_rel(FAILURES)]
        if c.get("run"):
            what = _short(c.get("stop_reason", DASH))
            calls = c.get("model_calls", DASH)
        elif c.get("result"):
            r = _json(ROOT / c["result"])
            src.append(c["result"])
            if "attempts" in r:
                what = "every attempt refused; scored anything: " + str(r["scored_anything"]).lower() \
                    if all(a["outcome"] == "refused" for a in r["attempts"]) else "an attempt was scored"
            else:
                what = "after-approval scoring on the changed copy: " + r["after_approval_scoring_on_the_changed_copy"]["outcome"]
            calls = DASH
        else:
            what, calls = c.get("pending", DASH), DASH
        fails.append({"cells": [f"case {c['case']}: {c['name']}", what, calls, c.get("run") or c.get("result") or DASH],
                      "sources": src})

    rec = _json(RECALL)
    recall = [{"cells": [f"version {v}, {name.replace('_', ' ')}", f"{m['found']}/{m['asked']} in the top {m['k']}",
                         ", ".join(p["id"] for p in m["per_question"] if not p["rank"]) or "none"],
               "sources": [_rel(RECALL)]} for v, sets in rec["versions"].items() for name, m in sets.items()]

    cols = ["run", "version", "table", "stop reason", "model calls", "final round", "development caught",
            "good rows flagged (development)", "yellow October, before the gate", "gate decision"]
    return [
        {"title": "Live runs, version 2 (model calls)", "kind": "runs", "columns": cols,
         "rows": [r for r in live if r["cells"][1] == 2]},
        {"title": "Live runs, version 1 (model calls)", "kind": "runs", "columns": cols,
         "rows": [r for r in live if r["cells"][1] != 2]},
        {"title": "The planner's extras runs (after approval)", "kind": "runs",
         "columns": ["run", "set", "result", "model calls"], "rows": extras},
        {"title": "Replays and scripted failure cases (no model calls)", "kind": "runs",
         "columns": ["run", "replayed from", "stop reason"], "rows": fixtures},
        {"title": "Interrupted runs", "kind": "runs",
         "columns": ["run", "table", "what happened", "model calls recorded"], "rows": interrupted},
        {"title": "After approval: frozen sets scored once, the diagnosis, the extras",
         "columns": ["what", "result", "good rows", "detail"], "rows": after},
        {"title": "Gate decisions (made in Ethan's own terminal)",
         "columns": ["run", "version", "decision", "reason (his words)", "yellow October influenced", "time"],
         "rows": gates},
        {"title": "Failure cases (scripted, not a model)",
         "columns": ["case", "what happened", "model calls", "record"], "rows": fails},
        {"title": "Search recall (Ethan's questions; the agents' own ranking)",
         "columns": ["version and question set", "found", "missed"], "rows": recall},
    ]


def _cell(x):
    return str(x).replace("|", "\\|")


def render(sections):
    L = ["# DataSentry run report", "",
         "Every number below is read from a recorded file, named in the row's last column (CONTRACT.md section 15). "
         "There are no totals: a sum is not in any recorded file. Every run folder is listed, interrupted ones too. "
         "Generated by `.venv/bin/python -m datasentry.report`; tests/test_report.py checks that every number in a row "
         "appears in one of its files. What the numbers mean is for the write-up.", ""]
    for sec in sections:
        L += [f"## {sec['title']}", ""]
        if not sec["rows"]:
            L += ["None recorded.", ""]
            continue
        cols = sec["columns"] + ["recorded in"]
        L += ["| " + " | ".join(cols) + " |", "|" + "---|" * len(cols)]
        for row in sec["rows"]:
            src = "<br>".join(f"`{s}`" for s in row["sources"])
            L.append("| " + " | ".join(_cell(c) for c in row["cells"]) + f" | {src} |")
        L.append("")
    return "\n".join(L)


def main():
    OUT.write_text(render(build()))
    print(f"written: {_rel(OUT)}")


if __name__ == "__main__":
    sys.exit(main())
