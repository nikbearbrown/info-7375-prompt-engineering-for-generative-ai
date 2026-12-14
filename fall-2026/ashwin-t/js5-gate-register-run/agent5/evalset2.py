"""Evaluation v2 (Ashwin's rulings F8 and F13). The original evaluation (eval/RESULT.*, agent5/evalset.py) is
kept unchanged; this writes eval/RESULT-v2.md and eval/RESULT-v2.json.

What changed from v1:
- self-contained: E4's Dec 6 evidence is read from eval/inputs/js4-dec6-7517734003.json (copied from JS4, with
  provenance and a sha256 check), not from the sibling JS4 folder (F8);
- each judged item goes through the real gate rule (gate.item_outcome, with the run's contradicted checks), so the
  F3 sponsorship fix applies (F8);
- mechanisms are reported apart: items the filter and gate judged (E1, E5-E11, P1-P4) and items excluded before
  judgment because the posting was closed or not listed (E2-E4) (F8, F13);
- a PLANTED misleading-salary case P4 (F13): a copy of E1 whose pay range is multiplied by ten. Its blind label
  must be in eval/LABELS-P4.md, written by Ashwin before this runs; without it, eval2 refuses.
Offline. Facts only. Exit 0 written · 2 refused (a label file or input missing).
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

from .canon import write_json
from .evalset import CLOSED, PLANTED, REAL, parse_labels, planted_copy
from .filter import KEEP, Filter, load_config
from .gate import item_from_job, item_outcome
from .greenhouse import normalize

E4_INPUT = "eval/inputs/js4-dec6-7517734003.json"
P4 = ("pay", ("$116,000", "$1,160,000"), ("$174,000", "$1,740,000"))   # PLANTED: the stated range, times ten
JUDGED = ["E1", "E5", "E6", "E7", "E8", "E9", "E10", "E11", "P1", "P2", "P3", "P4"]
EXCLUDED = ["E2", "E3", "E4"]


def planted_p4(job: dict) -> dict:
    j = planted_copy(job, ("title", job["title"]))          # a deep copy with no change
    for old, new in P4[1:]:
        if old not in j["content"]:
            raise ValueError(f"{old!r} not in E1's content")
        j["content"] = j["content"].replace(old, new, 1)
    return j


def _judge(flt: Filter, job: dict, board: str, availability: str, contradicted: bool, decision: dict = None):
    dec = decision or flt.classify(normalize(job, board))
    if dec["decision"] != KEEP:
        return {"verdict": "SKIP", "mechanism": "filter", "reasons": list(dec["reasons"])}
    item = item_from_job(job, board, availability)
    if availability == "not-checked":                        # the gate defers unchecked postings (ruling F2)
        return {"verdict": "DEFER", "mechanism": "gate", "reasons": list(dec["reasons"]) +
                ["gate: deferred, availability not checked (F2)"], "pay": item["pay"]}
    from .gate import location_conflict
    g = item_outcome(item, contradicted, location_conflict(job, board) if VERSION["n"] >= 3 else None)
    if g["outcome"] == "defer":                                 # R5 decision (evaluation v3): a person verifies
        return {"verdict": "DEFER", "mechanism": "gate", "reasons": list(dec["reasons"]) + [f"gate defer: {g['why']}"],
                "pay": item["pay"], "sponsorship": item["sponsorship"]}
    verdict = "KEEP" if g["outcome"] == "approvable" else "SKIP"
    reasons = list(dec["reasons"]) + [f"gate {g['outcome']}: {g['why']}"]
    if g["escalation"]["needed"]:
        reasons.append(f"escalation: {g['escalation']['why']}")
    return {"verdict": verdict, "mechanism": "gate" if verdict == "SKIP" else "filter+gate", "reasons": reasons,
            "pay": item["pay"], "sponsorship": item["sponsorship"]}


def evaluate2(root: Path, run_id: str) -> dict:
    root = Path(root)
    run_dir = root / "runs" / run_id
    labels = parse_labels((root / "eval/LABELS.md").read_text(encoding="utf-8"))
    labels.update(parse_labels((root / "eval/LABELS-P4.md").read_text(encoding="utf-8")))
    flt = Filter(load_config(root / "config/filter.json"))
    status = json.loads((run_dir / "status.json").read_text())
    decisions = {d["key"]: d for d in json.loads((run_dir / "decisions.json").read_text())}
    checks = json.loads((run_dir / "checks.json").read_text())
    contradicted = {c["posting_key"] for c in checks["claims"].values() if c["result"] == "contradicted"}
    jobs = {}
    for bk, b in status["boards"].items():
        for j in json.loads((run_dir / b["source_raw"]).read_bytes().decode("utf-8"))["jobs"]:
            jobs[(bk.split("/", 1)[1], str(j["id"]))] = j
    live = {(c["board"], c["id"]): c for c in checks["_liveness"]}

    def avail(board, pid):
        c = live.get((board, pid))
        if not c:
            return "not-checked"
        return "live" if c["http_status"] == 200 and c["result"] == "supported" else (
            "closed" if c["http_status"] == 404 else "not-checked")

    rows = {}
    for eid, (board, pid) in REAL.items():
        key = f"greenhouse/{board}/{pid}"
        job = jobs[(board, pid)]
        rows[eid] = dict(_judge(flt, job, board, avail(board, pid), key in contradicted, decisions.get(key)),
                         key=key, title=job["title"], planted=False)
    e1_board, e1_id = REAL["E1"]
    e1_key = f"greenhouse/{e1_board}/{e1_id}"
    e1 = jobs[(e1_board, e1_id)]
    plants = {k: planted_copy(e1, v) for k, v in PLANTED.items()}
    plants["P4"] = planted_p4(e1)
    for pid_, job in plants.items():
        rows[pid_] = dict(_judge(flt, job, e1_board, avail(e1_board, e1_id), e1_key in contradicted),
                          key=f"copy of {e1_key}", title=job["title"], planted=True,
                          change=list(PLANTED.get(pid_, ("pay", "$116,000->$1,160,000; $174,000->$1,740,000"))))
    absence = {(a["board"], a["id"]): a for a in checks["_absence"]}
    for eid, (board, pid) in CLOSED.items():
        a = absence.get((board, pid))
        rows[eid] = {"key": f"greenhouse/{board}/{pid}", "planted": False, "mechanism": "excluded before judgment",
                     "verdict": "SKIP" if a and a["http_status"] == 404 else "UNKNOWN",
                     "reasons": [f"closed: per-job recheck HTTP {a['http_status']} at {a['checked_utc']}; not in "
                                 "today's list, so the filter and gate never saw it" if a else "no recheck saved"]}
    e4 = json.loads((root / E4_INPUT).read_text())
    ok_hash = hashlib.sha256(e4["raw_response_text"].encode("utf-8")).hexdigest() == e4["check"]["response_sha256"]
    in_today = ("klaviyo", "7517734003") in jobs
    rows["E4"] = {"key": "greenhouse/klaviyo/7517734003", "planted": False, "mechanism": "excluded before judgment",
                  "verdict": "SKIP" if (ok_hash and e4["check"]["http_status"] == 404 and not in_today) else "UNKNOWN",
                  "reasons": [f"closed: JS4 per-job recheck HTTP {e4['check']['http_status']} at "
                              f"{e4['check']['checked_utc']} ({E4_INPUT}, sha256 {'matches' if ok_hash else 'MISMATCH'}); "
                              f"in today's list: {'yes' if in_today else 'no'}"]}
    for eid, r in rows.items():
        lab = labels.get(eid, {})
        r.update(ashwin=lab.get("label"), ashwin_reason=lab.get("reason"), agree=lab.get("label") == r["verdict"])

    def rate(ids):
        sk = sum(1 for e in ids if rows[e]["verdict"] == "SKIP")
        return {"n": len(ids), "skips": sk, "rate": round(sk / len(ids), 4) if ids else None,
                "deferred": [e for e in ids if rows[e]["verdict"] == "DEFER"]}

    v1_path = root / "eval/RESULT.json"
    v1 = json.loads(v1_path.read_text())["items"] if v1_path.exists() else {}
    changed = [{"id": e, "v1": v1[e]["verdict"], "v2": rows[e]["verdict"]} for e in JUDGED + EXCLUDED
               if e in v1 and v1[e]["verdict"] != rows[e]["verdict"]]
    order = JUDGED + EXCLUDED
    return {"run_id": run_id, "items": {e: rows[e] for e in order},
            "judged": rate(JUDGED), "excluded_before_judgment": rate(EXCLUDED), "combined": rate(order),
            "agree": sum(1 for e in order if rows[e]["agree"]), "n": len(order),
            "labeled_skip_agent_kept": [e for e in order if rows[e]["ashwin"] == "SKIP" and rows[e]["verdict"] == "KEEP"],
            "labeled_keep_agent_skipped": [e for e in order if rows[e]["ashwin"] == "KEEP" and rows[e]["verdict"] == "SKIP"],
            "changed_since_v1": changed}


def render2(res: dict) -> str:
    def pct(r):
        return f"{r['skips']}/{r['n']} ({100 * r['rate']:.1f}%)" if r["n"] else "n/a"
    lines = [f"# Evaluation v2 (run {res['run_id']})", "",
             "Written by `python3 -m agent5 eval2` after Ashwin's rulings F8 and F13. Facts only. The original v1 "
             "result is unchanged in `eval/RESULT.md`. P rows are **PLANTED** copies of E1; P4 is the "
             "misleading-salary case (its label is in `eval/LABELS-P4.md`).", "",
             "| ID | Posting | Mechanism | Ashwin | Agent | Agree | Agent's reasons |", "|---|---|---|---|---|---|---|"]
    for e, r in res["items"].items():
        tag = "PLANTED: " if r["planted"] else ""
        lines.append(f"| {e} | {tag}{r['key']} {r.get('title') or ''} | {r['mechanism']} | {r['ashwin']} | "
                     f"{r['verdict']} | {'yes' if r['agree'] else '**no**'} | {'; '.join(r['reasons'])} |")
    lines += ["",
              f"- Judged by the filter and gate (E1, E5–E11, P1–P4): skipped **{pct(res['judged'])}**"
              + (f"; deferred {', '.join(res['judged']['deferred'])}" if res["judged"]["deferred"] else "") + ".",
              f"- Excluded before judgment, closed or not listed (E2–E4): skipped {pct(res['excluded_before_judgment'])}.",
              f"- Combined: {pct(res['combined'])}. Agreement with Ashwin's labels: {res['agree']}/{res['n']}.",
              f"- Labeled SKIP, agent KEPT: {', '.join(res['labeled_skip_agent_kept']) or 'none'}.",
              f"- Labeled KEEP, agent SKIPPED: {', '.join(res['labeled_keep_agent_skipped']) or 'none'}.",
              "- Verdicts that changed since v1: " + (", ".join(f"{c['id']} {c['v1']} → {c['v2']}"
                                                            for c in res["changed_since_v1"]) or "none") + ".", ""]
    return "\n".join(lines)


VERSION = {"n": 2}


def run_eval2(root: Path, run_id: str, version: int = 2) -> int:
    """version 2: after rulings F8/F13. version 3: plus Ashwin's R5 decision (conflicting locations are deferred).
    Each version writes its own files and never overwrites an earlier result."""
    root = Path(root)
    out = root / f"eval/RESULT-v{version}.json"
    if out.exists():
        print(f"refused: {out.relative_to(root)} exists; earlier results are never overwritten")
        return 2
    VERSION["n"] = version
    for need in ("eval/LABELS.md", "eval/LABELS-P4.md", E4_INPUT):
        if not (root / need).exists():
            print(f"refused: {need} is missing" + (" (Ashwin writes P4's blind label first)" if "P4" in need else ""))
            return 2
    res = evaluate2(root, run_id)
    res["version"] = version
    if version >= 3:
        prev = json.loads((root / "eval/RESULT-v2.json").read_text())["items"]
        res["changed_since_v2"] = [{"id": e, "v2": prev[e]["verdict"], "v3": r["verdict"]}
                                   for e, r in res["items"].items() if e in prev and prev[e]["verdict"] != r["verdict"]]
    md = render2(res)
    if version >= 3:
        md = md.replace("# Evaluation v2", "# Evaluation v3").replace(
            "Written by `python3 -m agent5 eval2` after Ashwin's rulings F8 and F13.",
            "Written by `python3 -m agent5 eval3`: v2 plus Ashwin's R5 decision (conflicting location fields are "
            "deferred to a person). v1 and v2 are unchanged in `eval/RESULT.md` and `eval/RESULT-v2.md`.")
        md += "- Verdicts that changed since v2: " + (", ".join(f"{c['id']} {c['v2']} → {c['v3']}"
                                                            for c in res["changed_since_v2"]) or "none") + ".\n"
    write_json(out, res)
    (root / f"eval/RESULT-v{version}.md").write_text(md, encoding="utf-8")
    j = res["judged"]
    print(f"judged: skipped {j['skips']}/{j['n']}; excluded before judgment: "
          f"{res['excluded_before_judgment']['skips']}/{res['excluded_before_judgment']['n']}; agree "
          f"{res['agree']}/{res['n']}; changed since v1: {res['changed_since_v1']}\n"
          f"wrote eval/RESULT-v{version}.md and .json")
    return 0
