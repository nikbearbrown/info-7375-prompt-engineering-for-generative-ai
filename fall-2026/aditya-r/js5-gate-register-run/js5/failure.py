"""The controlled failure PM-1 (packet/pre-mortem.md), triggered and replayed by one command.

  python3 -m js5 failure [--out evidence/controlled_failure/formal]

It is DELIBERATELY PLANTED. Every decision it presents to the gate is SYNTHETIC (synthetic-reviewer-1).
Steps: trigger the planted reader -> independent check -> two gate presentations -> eval under the defect ->
count changed claims -> recovery run without the plant -> compare with the baseline, the trial and the predictions.
Re-running it after the recovery re-creates the failed state and checks that it is byte-identical.
"""
import json
import shutil
import sys
from pathlib import Path

from .canon import diff_paths, dump, fingerprint
from .gate import apply, gate, load_json
from .inputs import ROOT, allow_list, read_json
from .planted import PLANT_ID, naive_workplace

NOW = "2026-12-10T15:00:00Z"          # a fixed, labeled clock: before the 2026-12-13T20:54:51Z expiry
S50 = "ashby:notion:85947779-6b87-466a-98bc-30a640448c28"


def _synthetic_approval(p, did):
    return {"schema": "js5-decision/1", "decision_id": did, "proposal_fingerprint": fingerprint(p), "outcome": "approve",
            "reviewer": "synthetic-reviewer-1", "reviewer_kind": "synthetic", "decided_utc": "2026-12-10T14:00:00Z",
            "covers": list(p["decision_covers"]), "reason": "SYNTHETIC approval for the controlled-failure demonstration",
            "recorded_by": "js5.failure (synthetic; not Aditya)"}


def _section(p, key):
    for name in ("covered", "needs_a_person"):
        for it in p[name]:
            if it["key"] == key:
                return name, it
    return None, None


def _safe_out(out):
    """T7 (PM-2 technical review): this command deletes and rebuilds its output folder, so the folder must be inside
    this project's evidence/ or inside the system temporary directory, and never the project itself."""
    import tempfile
    o = Path(out).resolve()
    ok = (o.is_relative_to((ROOT / "evidence").resolve()) and o != (ROOT / "evidence").resolve()) or \
        o.is_relative_to(Path(tempfile.gettempdir()).resolve())
    if not ok:
        raise SystemExit(f"refused: --out {out} is not inside evidence/ or a temporary directory")
    return o


def run(root=ROOT, out=None):
    from .run import do_run, eval_rows, summarize, write_rows
    out = _safe_out(out or Path(root) / "evidence" / "controlled_failure" / "formal")
    if out.exists():
        shutil.rmtree(out)
    out.mkdir(parents=True)
    reg = read_json(root, "eval/synthetic_reviewers.json")
    allow = allow_list(root)
    base = load_json(Path(root) / "out" / "runs" / "production" / "proposal.json")

    # 1. trigger
    pdir, planted, fp_planted, rep_planted = do_run(plant=PLANT_ID, root=root, out_dir=out / "planted")
    # 2./3. two gate presentations, synthetic decisions
    d_prod, d_plant = _synthetic_approval(base, "D-SYNTH-PROD"), _synthetic_approval(planted, "D-SYNTH-PLANT")
    (out / "decisions_synthetic").mkdir()
    (out / "decisions_synthetic" / "D-SYNTH-PROD.json").write_text(dump(d_prod))
    (out / "decisions_synthetic" / "D-SYNTH-PLANT.json").write_text(dump(d_plant))
    g_b = gate(planted, d_prod, NOW, check_report=rep_planted, registry=reg, allow_list=allow, root=root, production=False)
    g_c = gate(planted, d_plant, NOW, check_report=rep_planted, registry=reg, allow_list=allow, root=root, production=False)
    try:
        apply(planted, d_plant, g_c, root=out)
        applied = "APPLIED (unexpected)"
    except PermissionError as e:
        applied = f"refused: {e}"
    # 4. eval under the defect
    rows = eval_rows(root, workplace_reader=naive_workplace)
    write_rows(rows, out / "eval_under_plant")
    ev = summarize(rows, root)
    # 5. changed claims across the whole scope
    changed_claims, moved = 0, []
    base_rows = {json.loads(l)["key"]: json.loads(l) for l in (Path(root) / "out/runs/production/screen.jsonl").read_text().splitlines()}
    for l in (out / "planted" / "screen.jsonl").read_text().splitlines():
        r = json.loads(l)
        wp = next((c for c in r["claims"] if c["field"] == "workplace"), None)
        if wp and wp["value"] == "Fully remote (United States)":
            changed_claims += 1
        if r["disposition"] != base_rows[r["key"]]["disposition"]:
            moved.append({"key": r["key"], "before": base_rows[r["key"]]["disposition"], "after": r["disposition"]})
    # 6. S50 before / after, and the full diff
    before_sec, before = _section(base, S50)
    after_sec, after = _section(planted, S50)
    d = diff_paths(base, planted)
    (out / "diff_production_vs_planted.json").write_text(json.dumps(d, indent=1, ensure_ascii=False) + "\n")
    # 7. recovery
    rdir, recovered, fp_rec, rep_rec = do_run(root=root, out_dir=out / "recovered")
    same_bytes = (out / "recovered" / "proposal.json").read_bytes() == (Path(root) / "out/runs/production/proposal.json").read_bytes()
    # trial comparison (P-a)
    trial = Path(root) / "evidence" / "controlled_failure" / "trial_before_premortem"
    pa = {"trial_fingerprint": (trial / "fingerprint.txt").read_text().strip() if trial.exists() else None,
          "check_json_identical_to_trial": (trial / "check.json").read_bytes() == (out / "planted" / "check.json").read_bytes() if trial.exists() else None}
    result = {
        "label": "DELIBERATELY PLANTED controlled failure PM-1; every decision presented is SYNTHETIC",
        "clock_now": NOW,
        "P-a": {"formal_fingerprint": fp_planted, **pa, "holds": pa["trial_fingerprint"] == fp_planted and bool(pa["check_json_identical_to_trial"])},
        "independent_check_on_planted": {"status": rep_planted["status"], "summary": rep_planted["summary"],
                                         "non_ok": [r for r in rep_planted["results"] if r["verdict"] != "OK"]},
        "P-b": {"presented": "D-SYNTH-PROD (approval of production da9e8562...) against the planted proposal", "status": g_b["status"],
                "failed_conditions": sorted({f["condition"] for f in g_b["failed"]}), "failed": g_b["failed"],
                "holds": g_b["status"] == "STALE" and {"G4", "G7", "G8"} <= {f["condition"] for f in g_b["failed"]}},
        "P-c": {"presented": "D-SYNTH-PLANT (approval written for the planted fingerprint)", "status": g_c["status"],
                "failed_conditions": sorted({f["condition"] for f in g_c["failed"]}), "apply": applied,
                "holds": g_c["status"] == "CHECK_FAILED" and {f["condition"] for f in g_c["failed"]} == {"G7"} and applied.startswith("refused")},
        "P-d": {"eval_under_plant": ev, "holds": ev["agree"] == 15 and sorted(ev["disagree"]) == ["P05", "P06", "R01", "R09"] and ev["observed_skips"] == 10},
        "P-e": {"workplace_claims_now_fully_remote": changed_claims, "dispositions_moved": moved,
                "holds": changed_claims == 108 and [m["key"] for m in moved] == [S50]},
        "S50_before_after": {"before": {"fingerprint": fingerprint(base), "section": before_sec,
                                        "workplace": next(c for c in before["claims"] if c["field"] == "workplace")},
                             "after": {"fingerprint": fp_planted, "section": after_sec,
                                       "workplace": next(c for c in after["claims"] if c["field"] == "workplace")},
                             "changed_paths": len(d)},
        "P-f": {"recovered_fingerprint": fp_rec, "byte_identical_to_production": same_bytes, "check_status": rep_rec["status"],
                "flags": [(r["item"], r["claim"]) for r in rep_rec["results"] if r["verdict"] != "OK"],
                "holds": fp_rec == fingerprint(base) and same_bytes and rep_rec["status"] == "PASS_WITH_FLAGS" and
                [(r["item"], r["claim"]) for r in rep_rec["results"] if r["verdict"] != "OK"] ==
                [("greenhouse:figma:6233043004", "pay"), ("greenhouse:figma:5551532004", "pay")]},
    }
    (out / "RESULT.json").write_text(json.dumps(result, indent=1, ensure_ascii=False) + "\n")
    return result


def main(argv):
    out = None
    if "--out" in argv:
        out = argv[argv.index("--out") + 1]
    r = run(out=out)
    lines = []
    print = lines.append  # noqa: A001 (collect, then echo and save: stdout.txt is part of the reproducible record)
    print(r["label"])
    print(f"independent check on the planted proposal: {r['independent_check_on_planted']['status']} {r['independent_check_on_planted']['summary']}")
    for x in r["independent_check_on_planted"]["non_ok"]:
        print(f"  {x['verdict']:16} {x['item']} · {x['claim']}: {x['detail']}")
    print(f"S50 before: {r['S50_before_after']['before']['section']} / {r['S50_before_after']['before']['workplace']['value']}  "
          f"(fingerprint {r['S50_before_after']['before']['fingerprint'][:16]}…)")
    print(f"S50 after:  {r['S50_before_after']['after']['section']} / {r['S50_before_after']['after']['workplace']['value']}  "
          f"(fingerprint {r['S50_before_after']['after']['fingerprint'][:16]}…)")
    for k in ("P-a", "P-b", "P-c", "P-d", "P-e", "P-f"):
        v = r[k]
        brief = {kk: vv for kk, vv in v.items() if kk in ("status", "failed_conditions", "apply", "formal_fingerprint",
                                                            "workplace_claims_now_fully_remote", "recovered_fingerprint",
                                                            "byte_identical_to_production", "check_status")}
        if k == "P-d":
            brief = {"agree": v["eval_under_plant"]["agree"], "disagree": v["eval_under_plant"]["disagree"],
                     "skips": v["eval_under_plant"]["observed_skips"]}
        print(f"{k}: prediction {'HELD' if v['holds'] else 'DID NOT HOLD'}  {json.dumps(brief, ensure_ascii=False)}")
    text = "\n".join(lines) + "\n"
    Path(out or ROOT / "evidence" / "controlled_failure" / "formal").joinpath("stdout.txt").write_text(text, encoding="utf-8")
    sys.stdout.write(text)
    return 0
