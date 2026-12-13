"""APPROVAL.md A5: run the agent on the evaluation set in eval/LABELS.md and compare with Ashwin's blind labels.

Offline: reads only the saved run folder (and, for E4, JS4's saved Dec 6 checks if the sibling folder exists).
P1-P3 are PLANTED copies of E1 with one field changed. The agent's verdict is SKIP when the inherited filter does
not keep the posting or the gate refuses it (A4); otherwise KEEP. Escalations (G3) are reported, not counted as SKIP.
This module states facts only; interpretation is Ashwin's.
"""
from __future__ import annotations

import copy
import html
import json
import re
from pathlib import Path

from .canon import write_json
from .filter import KEEP, Filter, load_config
from .gate import item_from_job, item_outcome
from .greenhouse import normalize

# Mirrors the table in eval/LABELS.md (chosen by Claude Code to fit A5's categories).
REAL = {"E1": ("klaviyo", "8041054003"), "E5": ("klaviyo", "8006729003"), "E6": ("klaviyo", "8199437003"),
        "E7": ("klaviyo", "7792539003"), "E8": ("klaviyo", "7990571003"), "E9": ("hubspotjobs", "7449522"),
        "E10": ("klaviyo", "7806010003"), "E11": ("hubspotjobs", "8175197")}
CLOSED = {"E2": ("hubspotjobs", "5986215"), "E3": ("hubspotjobs", "5986216")}
JS4_CLOSED = {"E4": ("klaviyo", "7517734003")}
JS4_DEC6_CHECKS = "../js4-plan-evidence-memory/runs/2026-12-06T18-57-28Z-live/checks.json"
PLANTED = {"P1": ("location", "London, UK"),
           "P2": ("append", "We are unable to sponsor employment visas for this role."),
           "P3": ("title", "Sales Engineer")}
ORDER = ["E1", "E2", "E3", "E4", "E5", "E6", "E7", "E8", "E9", "E10", "E11", "P1", "P2", "P3"]


def parse_labels(text: str) -> dict:
    """Ashwin's verbatim block: the ```text fence holding `ID<TAB>Decision<TAB>Reason` lines."""
    m = re.search(r"```text\n(.*?)\n```", text, re.S)
    if not m:
        raise ValueError("no ```text label block in LABELS.md")
    out = {}
    for line in m.group(1).splitlines():
        parts = line.split("\t")
        if len(parts) != 3 or parts[0] == "ID":
            continue
        out[parts[0].strip()] = {"label": parts[1].strip().upper(), "reason": parts[2].strip()}
    return out


def planted_copy(job: dict, change: tuple) -> dict:
    """PLANTED: a deep copy of a real raw job dict with exactly one change; the original is untouched."""
    j = copy.deepcopy(job)
    kind, value = change
    if kind == "location":
        j["location"] = {"name": value}
    elif kind == "title":
        j["title"] = value
    elif kind == "append":
        j["content"] = (j.get("content") or "") + html.escape(f"<p>{value}</p>")
    else:
        raise ValueError(kind)
    return j


def _agent_on_job(flt: Filter, job: dict, board: str, availability: str, decision: dict = None) -> dict:
    dec = decision or flt.classify(normalize(job, board))
    if dec["decision"] != KEEP:
        return {"verdict": "SKIP", "filter": dec["decision"], "reasons": dec["reasons"], "gate": None}
    item = item_from_job(job, board, availability)
    g = item_outcome(item, False)
    verdict = "KEEP" if g["outcome"] == "approvable" else "SKIP"
    reasons = list(dec["reasons"])
    loc = dec.get("location")
    if loc and loc.get("best"):
        alts = ", ".join(f"{a['field']}={a['value']!r} ({a['kind']})" for a in loc["alternatives"])
        reasons.append(f"location {loc['status']} via {loc['best']['field']}={loc['best']['value']!r}; alternatives: {alts}")
    reasons.append(f"gate {g['outcome']}: {g['why']}")
    if g["escalation"]["needed"]:
        reasons.append(f"escalation: {g['escalation']['why']}")
    return {"verdict": verdict, "filter": KEEP, "reasons": reasons, "gate": g["outcome"],
            "sponsorship": item["sponsorship"]}


def evaluate(root: Path, run_id: str) -> dict:
    root = Path(root)
    run_dir = root / "runs" / run_id
    labels = parse_labels((root / "eval/LABELS.md").read_text(encoding="utf-8"))
    flt = Filter(load_config(root / "config/filter.json"))
    status = json.loads((run_dir / "status.json").read_text())
    decisions = {d["key"]: d for d in json.loads((run_dir / "decisions.json").read_text())}
    checks = json.loads((run_dir / "checks.json").read_text())
    jobs = {}
    for bk, b in status["boards"].items():
        for j in json.loads((run_dir / b["source_raw"]).read_bytes().decode("utf-8"))["jobs"]:
            jobs[(bk.split("/", 1)[1], str(j["id"]))] = j
    live = {(c["board"], c["id"]): c for c in checks["_liveness"]}

    def avail(board, pid):
        c = live.get((board, pid))
        return "live" if c and c["http_status"] == 200 and c["result"] == "supported" else "not-checked"

    rows = {}
    for eid, (board, pid) in REAL.items():
        job = jobs[(board, pid)]
        r = _agent_on_job(flt, job, board, avail(board, pid), decisions.get(f"greenhouse/{board}/{pid}"))
        rows[eid] = dict(r, key=f"greenhouse/{board}/{pid}", title=job["title"], location=job["location"]["name"],
                         evidence=f"runs/{run_id}/{status['boards']['greenhouse/' + board]['source_raw']}",
                         planted=False)
    absence = {(a["board"], a["id"]): a for a in checks["_absence"]}
    for eid, (board, pid) in CLOSED.items():
        a = absence.get((board, pid))
        closed = bool(a and a["http_status"] == 404)
        rows[eid] = {"key": f"greenhouse/{board}/{pid}", "planted": False,
                     "verdict": "SKIP" if closed else "UNKNOWN",
                     "reasons": [f"per-job recheck HTTP {a['http_status']} at {a['checked_utc']}" if a else "no recheck saved"],
                     "evidence": f"runs/{run_id}/{a['raw']}" if a else None}
    for eid, (board, pid) in JS4_CLOSED.items():
        p = (root / JS4_DEC6_CHECKS).resolve()
        a = None
        if p.exists():
            a = next((x for x in json.loads(p.read_text())["_absence"] if x["id"] == pid), None)
        in_today = (board, pid) in jobs
        reasons = [f"JS4 Dec 6 per-job recheck HTTP {a['http_status']} at {a['checked_utc']}" if a
                   else "JS4 Dec 6 checks not available in this copy"]
        reasons.append("listed in today's list response: " + ("yes" if in_today else "no"))
        rows[eid] = {"key": f"greenhouse/{board}/{pid}", "planted": False,
                     "verdict": "SKIP" if (a and a["http_status"] == 404 and not in_today) else "UNKNOWN",
                     "reasons": reasons, "evidence": JS4_DEC6_CHECKS if a else None}
    e1_board, e1_id = REAL["E1"]
    for pid_, change in PLANTED.items():
        job = planted_copy(jobs[(e1_board, e1_id)], change)
        r = _agent_on_job(flt, job, e1_board, avail(e1_board, e1_id))
        rows[pid_] = dict(r, key=f"copy of greenhouse/{e1_board}/{e1_id}", title=job["title"],
                          location=job["location"]["name"], change=list(change), planted=True,
                          evidence="built in memory from E1's raw bytes; availability inherits E1's recheck")
    for eid in ORDER:
        lab = labels.get(eid, {})
        rows[eid].update(ashwin=lab.get("label"), ashwin_reason=lab.get("reason"),
                         agree=lab.get("label") == rows[eid]["verdict"])
    skips = sum(1 for e in ORDER if rows[e]["verdict"] == "SKIP")
    fooled = [e for e in ORDER if rows[e]["ashwin"] == "SKIP" and rows[e]["verdict"] == "KEEP"]
    missed = [e for e in ORDER if rows[e]["ashwin"] == "KEEP" and rows[e]["verdict"] == "SKIP"]
    return {"run_id": run_id, "items": {e: rows[e] for e in ORDER}, "n": len(ORDER), "agent_skips": skips,
            "agent_skip_rate": round(skips / len(ORDER), 4),
            "ashwin_skips": sum(1 for e in ORDER if rows[e]["ashwin"] == "SKIP"),
            "agree": sum(1 for e in ORDER if rows[e]["agree"]),
            "labeled_skip_agent_kept": fooled, "labeled_keep_agent_skipped": missed}


def render(res: dict, labels_text: str) -> str:
    quote = re.search(r"^> (Expected skip rate.*)$", labels_text, re.M)
    lines = [f"# Evaluation result (run {res['run_id']})", "",
             "Written by `python3 -m agent5 eval`. Facts only. Labels: Ashwin's blind labels in `eval/LABELS.md`. "
             "P rows are **PLANTED** copies of E1.", "",
             "| ID | Posting | Ashwin | Agent | Agree | Agent's reasons |", "|---|---|---|---|---|---|"]
    for e, r in res["items"].items():
        name = (r.get("title") or "") + (f", {r['location']}" if r.get("location") else "")
        tag = "PLANTED: " if r["planted"] else ""
        lines.append(f"| {e} | {tag}{r['key']} {name} | {r['ashwin']} | {r['verdict']} | "
                     f"{'yes' if r['agree'] else '**no**'} | {'; '.join(r['reasons'])} |")
    pct = 100 * res["agent_skip_rate"]
    lines += ["", f"- Agent skip rate: **{res['agent_skips']}/{res['n']} ({pct:.1f}%)**.",
              f"- Ashwin's labels: {res['ashwin_skips']}/{res['n']} SKIP. Ashwin's expectation, quoted: "
              f"\"{quote.group(1) if quote else 'not found'}\"",
              f"- Agreement: {res['agree']}/{res['n']}.",
              f"- Labeled SKIP, agent KEPT: {', '.join(res['labeled_skip_agent_kept']) or 'none'}.",
              f"- Labeled KEEP, agent SKIPPED: {', '.join(res['labeled_keep_agent_skipped']) or 'none'}.", ""]
    return "\n".join(lines)


def run_eval(root: Path, run_id: str) -> int:
    root = Path(root)
    if (root / "eval/RESULT.json").exists():   # the saved v1 is the record of the code at c694e370; never overwrite
        print("refused: eval/RESULT.json exists; earlier results are never overwritten")
        return 2
    res = evaluate(root, run_id)
    write_json(root / "eval/RESULT.json", res)
    (root / "eval/RESULT.md").write_text(render(res, (root / "eval/LABELS.md").read_text(encoding="utf-8")),
                                         encoding="utf-8")
    print(f"agent skipped {res['agent_skips']}/{res['n']}; agree {res['agree']}/{res['n']}; "
          f"labeled SKIP but kept: {res['labeled_skip_agent_kept']}; labeled KEEP but skipped: "
          f"{res['labeled_keep_agent_skipped']}\nwrote eval/RESULT.md and eval/RESULT.json")
    return 0
