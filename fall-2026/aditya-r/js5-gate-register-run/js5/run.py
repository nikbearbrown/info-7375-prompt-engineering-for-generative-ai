"""JS5 command line. Offline: no command makes a network request.

  python3 -m js5 run [--name production] [--rules S1|S1.1] [--batch 1] [--plant naive-workplace]
  python3 -m js5 check out/runs/<name>/proposal.json            the independent checker (js5/checker.py)
  python3 -m js5 show out/runs/<name>/proposal.json             re-render the view, recompute the fingerprint
  python3 -m js5 diff A/proposal.json B/proposal.json           every changed JSON path
  python3 -m js5 decision-template out/runs/<name>/proposal.json
  python3 -m js5 gate PROPOSAL DECISION [--now 2026-12-10T15:00:00Z] [--apply]
  python3 -m js5 eval                                           the frozen evaluation set -> eval/results/
  python3 -m js5 failure                                        the controlled failure PM-1, triggered/replayed
  python3 -m js5 failure2                                       the controlled failure PM-2 (temporary copy), triggered/replayed
  python3 -m js5 status                                         paused or not

Every command except `status` refuses while a file named PAUSED exists in this folder (REGISTER.md, Owners).
"""
import csv
import io
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

from . import checker
from .canon import diff_paths, dump, fingerprint
from .gate import apply, gate, is_paused, load_json
from .inputs import ROOT, load_all, read_json
from .proposal import build, render
from .screen import screen_all

PLANTED_BOARD = ("planted", "js5-planted", "eval/planted/planted_board.json", "greenhouse")


def _arg(argv, name, default=None):
    if name in argv:
        i = argv.index(name)
        v = argv[i + 1]
        del argv[i:i + 2]
        return v
    return default


def _flag(argv, name):
    if name in argv:
        argv.remove(name)
        return True
    return False


def write_run(out_dir, p, keys_blob, results, root=ROOT):
    out_dir.mkdir(parents=True, exist_ok=True)
    fp = fingerprint(p)
    (out_dir / "proposal.json").write_text(dump(p), encoding="utf-8")
    (out_dir / "fingerprint.txt").write_text(fp + "\n")
    (out_dir / "filter_rejected_keys.txt").write_bytes(keys_blob)
    (out_dir / "PROPOSAL.md").write_text(render(p, fp), encoding="utf-8")
    with open(out_dir / "screen.jsonl", "w", encoding="utf-8") as f:
        for r in sorted(results, key=lambda r: r["key"]):
            f.write(json.dumps(r, sort_keys=True, ensure_ascii=False) + "\n")
    rep = checker.check(out_dir / "proposal.json", root)
    (out_dir / "check.json").write_text(json.dumps(rep, indent=1, sort_keys=True, ensure_ascii=False) + "\n", encoding="utf-8")
    return fp, rep


RULES = ("S1", "S1.1")


def do_run(name="production", batch=1, plant=None, root=ROOT, out_dir=None, rules="S1", *, provenance_check=True):
    """rules S1 = the reviewed version (reproduces out/runs/production/ and the PM-1 record byte for byte);
    S1.1 = quotes mapped to the exact source text (X1, Aditya 2026-12-10) -> out/runs/corrected/."""
    if rules not in RULES:
        raise SystemExit(f"unknown rules {rules!r}; choose one of {RULES}")
    data = load_all(root, provenance_check=provenance_check)
    data["scope"]["rules_version"] = rules
    reader = None
    if plant:
        from .planted import PLANT_ID, naive_workplace
        if plant != PLANT_ID:
            raise SystemExit(f"unknown plant {plant!r}")
        reader = naive_workplace
    results = screen_all(data, workplace_reader=reader, keys_expected=data["carried_forward"])
    prior = read_json(root, "config/prior_labels.json")["labels"]
    p, keys_blob = build(data, results, prior, batch=batch, plant=plant)
    out_dir = Path(out_dir) if out_dir else Path(root) / "out" / "runs" / name
    fp, rep = write_run(out_dir, p, keys_blob, results, root)
    return out_dir, p, fp, rep


def cmd_run(argv):
    name = _arg(argv, "--name", "production")
    batch = int(_arg(argv, "--batch", "1"))
    plant = _arg(argv, "--plant")
    rules = _arg(argv, "--rules", "S1")
    if argv:                                            # T8: no silent options (there is no switch for provenance)
        print(f"refused: unknown argument(s) {argv}")
        return 2
    out_dir, p, fp, rep = do_run(name, batch, plant, rules=rules)
    print(f"{p['label']}")
    print(f"fingerprint {fp}")
    print(f"covers {p['decision_covers']}")
    print(f"counts {json.dumps(p['counts'], sort_keys=True)}")
    print(f"independent check: {rep['status']} {rep['summary']}")
    for r in rep["results"]:
        if r["verdict"] != "OK":
            print(f"  {r['verdict']:16} {r['item']} · {r['claim']}: {r['detail']}")
    print(f"-> {out_dir.relative_to(ROOT)}/")
    return 0 if rep["status"] != "FAIL" else 3


def cmd_show(argv):
    p = load_json(argv[0])
    fp = fingerprint(p)
    print(render(p, fp))
    side = Path(argv[0]).parent / "fingerprint.txt"
    if side.exists():
        print(f"\nrecomputed fingerprint {fp} · fingerprint.txt {'matches' if side.read_text().strip() == fp else 'DIFFERS'}")
    return 0


def cmd_diff(argv):
    a, b = load_json(argv[0]), load_json(argv[1])
    d = diff_paths(a, b)
    print(f"A {fingerprint(a)}\nB {fingerprint(b)}\n{len(d)} changed paths")
    for x in d:
        print(json.dumps(x, ensure_ascii=False))
    return 0


def cmd_template(argv):
    p = load_json(argv[0])
    t = {"schema": "js5-decision/1", "decision_id": "D-YYYYMMDD-NN", "proposal_fingerprint": fingerprint(p),
         "outcome": "", "reviewer": "aditya-r", "reviewer_kind": "human", "decided_utc": "",
         "covers": p["decision_covers"], "reason": "", "recorded_by": "aditya-r",
         "_how": "Fill outcome (approve|refuse|defer|escalate), decided_utc (UTC, Z) and reason in your own words. "
                "For escalate add escalate_to and question. A blank template is not a decision: the gate returns INVALID_DECISION."}
    print(json.dumps(t, indent=1, ensure_ascii=False))
    return 0


def _decision_records(root=ROOT):
    d = Path(root) / "decisions"
    return [json.loads(f.read_text()) for f in sorted(d.glob("*.json"))] if d.is_dir() else []


def cmd_gate(argv):
    """The production gate only (review 2026-12-10, RF1): Aditya's registry, human decisions, the decision file
    inside decisions/ (RF10), and the independent checker re-run on the proposal here (not read from disk)."""
    now = _arg(argv, "--now") or datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    do_apply = _flag(argv, "--apply")
    if any(a.startswith("--") for a in argv):
        print(f"refused: unknown option(s) {[a for a in argv if a.startswith('--')]}. The gate has no test or registry switch.")
        return 2
    dpath = Path(argv[1]).resolve()
    if not dpath.is_relative_to((ROOT / "decisions").resolve()):
        print(f"refused: a decision must be a file in decisions/ (got {argv[1]})")
        return 2
    p, d = load_json(argv[0]), load_json(dpath)
    rep = checker.check(Path(argv[0]), ROOT)
    from .inputs import allow_list
    records = [r for r in _decision_records() if isinstance(r, dict)]
    res = gate(p, d, now, check_report=rep, registry=read_json(ROOT, "config/reviewers.json"), allow_list=allow_list(ROOT),
               revocations=[r for r in records if r.get("outcome") == "revoke"],
               prior_decisions=[r for r in records if r.get("outcome") == "refuse"], production=True)
    res["independent_check_rerun"] = {"status": rep["status"], "summary": rep["summary"]}
    if res["status"] == "STALE" and isinstance(d, dict):
        res["note"] = "decision was for a different proposal; run `python3 -m js5 diff <old> <new>` to see what changed"
    print(json.dumps(res, indent=1, ensure_ascii=False))
    if do_apply:
        try:
            print(json.dumps(apply(p, d, res), indent=1))
        except PermissionError as e:
            print(str(e))
            return 4
    return 0 if res["status"] in ("APPROVED", "REFUSED", "DEFERRED", "ESCALATED") else 4


# ------------------------------------------------------------------ the frozen evaluation set

def eval_rows(root=ROOT, workplace_reader=None, rules="S1"):
    ev = read_json(root, "eval/EVAL_SET.json")
    data = load_all(root, extra_boards=[PLANTED_BOARD])
    data["scope"]["rules_version"] = rules
    results = {r["key"]: r for r in screen_all(data, workplace_reader=workplace_reader, keys_expected=[i["key"] for i in ev["items"]])}
    prior = read_json(root, "config/prior_labels.json")["labels"]
    rows = []
    for it in ev["items"]:
        r = results[it["key"]]
        req_ok = set(it["required_reasons"]) <= set(r["reasons"])
        forb_hit = sorted(set(it["forbidden_reasons"]) & set(r["reasons"]))
        agree = r["disposition"] == it["expected_disposition"] and req_ok and not forb_hit
        ev_text = []
        for c in r["claims"]:
            for e in c.get("evidence", []):
                if e.get("kind") == "quote":
                    ev_text.append(f"{c['field']}: “{e['text']}”")
                elif e.get("kind") == "field":
                    ev_text.append(f"{c['field']}: {e['field']}={json.dumps(e['value'])}")
                elif e.get("kind") in ("per_job", "board"):
                    ev_text.append(f"{c['field']}: {c['value']}")
        pl = prior.get(it["key"])
        rows.append({"id": it["id"], "key": it["key"], "source": it["source"], "category": it["category"],
                     "expected": it["expected_disposition"], "expected_reasons": "+".join(it["required_reasons"]),
                     "forbidden_reasons": "+".join(it["forbidden_reasons"]),
                     "observed": r["disposition"], "observed_reasons": "+".join(r["reasons"]), "flags": "+".join(r["flags"]),
                     "agree": "yes" if agree else "no",
                     "why_not": "" if agree else "; ".join(x for x in [
                         f"disposition {r['disposition']} != {it['expected_disposition']}" if r["disposition"] != it["expected_disposition"] else "",
                         f"missing {sorted(set(it['required_reasons']) - set(r['reasons']))}" if not req_ok else "",
                         f"forbidden present {forb_hit}" if forb_hit else ""] if x),
                     "skip": "yes" if r["disposition"] == "SKIP" else "no",
                     "frozen_filter": r["filter"]["arithmetic"],
                     "expected_reason_text": it["reason"],
                     "evidence": " | ".join(dict.fromkeys(ev_text))[:1500],
                     "prior_label_in_eval_set": it.get("prior_human_label", ""),
                     "prior_label_on_record": f"{pl['label']} ({pl['sheet_id']})" if pl else "none",
                     "prediction_before_running": it.get("prediction_before_running", "")})
    return rows


def summarize(rows, root=ROOT):
    n = len(rows)
    skips = sum(r["skip"] == "yes" for r in rows)
    exp_skips = sum(r["expected"] == "SKIP" for r in rows)
    agree = sum(r["agree"] == "yes" for r in rows)
    return {"denominator": n, "observed_skips": skips, "observed_skip_rate_percent_1dp": f"{100 * skips / n:.1f}",
            "expected_skips": exp_skips, "expected_skip_rate_percent_1dp": f"{100 * exp_skips / n:.1f}",
            "agree": agree, "disagree": [r["id"] for r in rows if r["agree"] == "no"],
            "observed_by_disposition": {d: sum(r["observed"] == d for r in rows) for d in ("INCLUDE", "SKIP", "DEFER")},
            "eval_set_sha256": __import__("hashlib").sha256((Path(root) / "eval/EVAL_SET.json").read_bytes()).hexdigest(),
            "prior_label_metadata_mismatches": [r["id"] for r in rows if r["prior_label_on_record"] != "none"
                                                and r["prior_label_in_eval_set"].lower().startswith("none")]}


def write_rows(rows, out):
    out.mkdir(parents=True, exist_ok=True)
    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=list(rows[0].keys()), lineterminator="\n")
    w.writeheader()
    w.writerows(rows)
    (out / "rows.csv").write_text(buf.getvalue(), encoding="utf-8")


def cmd_eval(argv, root=ROOT):
    rows = eval_rows(root)
    out = Path(root) / "eval" / "results"
    write_rows(rows, out)
    summary = summarize(rows, root)
    (out / "summary.json").write_text(json.dumps(summary, indent=1, sort_keys=True) + "\n")
    print(json.dumps(summary, indent=1, sort_keys=True))
    for r in rows:
        print(f"{r['id']:4} {r['agree']:3} expected {r['expected']:7} observed {r['observed']:7} {r['observed_reasons'] or '-'}  {r['why_not']}")
    return 0


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    if not argv:
        print(__doc__)
        return 2
    cmd, rest = argv[0], argv[1:]
    if cmd == "status":
        print("PAUSED" if is_paused() else "not paused")
        return 0
    if is_paused():
        print("refused: the agent is paused (a file named PAUSED exists in the JS5 folder). Remove it to resume.")
        return 5
    table = {"run": cmd_run, "show": cmd_show, "diff": cmd_diff, "decision-template": cmd_template, "gate": cmd_gate,
             "eval": cmd_eval, "check": lambda a: checker.main(a),
             "failure": lambda a: __import__("js5.failure", fromlist=["main"]).main(a),
             "failure2": lambda a: __import__("js5.failure2", fromlist=["main"]).main(a)}
    if cmd not in table:
        print(__doc__)
        return 2
    return table[cmd](rest)
