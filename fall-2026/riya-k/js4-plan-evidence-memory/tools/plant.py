"""EVIDENCE.md §2: three planted errors against a REAL run. Writes PLANTED-*.json next to it; never edits the run.

    python3 tools/plant.py --run runs/runs/<run_id>
"""
import argparse
import gzip
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from js4 import checks, report  # noqa: E402
from js4.vstore import VStore  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", required=True)
    run_dir = Path(ap.parse_args().run)
    rep = json.loads((run_dir / "report.json").read_text())
    out = {"run_id": rep["run_id"], "note": "PLANTED errors on copies; the real report is unchanged", "plants": []}

    # P1 C-TRACE: the summary says 99 new; the files say otherwise.
    s = json.loads(json.dumps(rep["summary"]))
    real_new = s["total_new"]
    s["total_new"] = 99
    mism = report.c_trace(s, report.recount(run_dir))
    out["plants"].append({"plant": "P1 summary total_new changed %d -> 99" % real_new, "check": "C-TRACE",
                          "caught": bool(mism), "mismatches": mism,
                          "control_unplanted": report.c_trace(rep["summary"], report.recount(run_dir))})
    planted_rep = dict(rep, summary=s, c_trace={"verdict": "fail" if mism else "pass", "mismatches": mism})
    (run_dir / "PLANTED-WITHHELD.md").write_text("<!-- PLANTED copy (tools/plant.py P1); the real report is report.md -->\n"
                                                  + report.markdown(planted_rep))

    # P2 C-QUOTE: one word changed in a real sponsorship quote.
    claims = [json.loads(l) for l in gzip.open(run_dir / "claims.jsonl.gz")]
    c = next(x for x in claims if x["claim"] == "work_auth" and x["quote"] and "do sponsor" in x["quote"])
    raw = checks.raw_index((ROOT.parent / c["source"]["raw"]).read_bytes())
    system = c["board"].split(":")[0]
    real = checks.c_quote(c, raw, system)
    planted = dict(c, quote=c["quote"].replace("do sponsor", "do not sponsor"))
    p2 = checks.c_quote(planted, raw, system)
    out["plants"].append({"plant": "P2 quote 'do sponsor' -> 'do not sponsor'", "check": "C-QUOTE", "posting": c["id"],
                          "board": c["board"], "real_verdict": real["verdict"], "planted_verdict": p2["verdict"],
                          "caught": p2["verdict"] == "fail", "planted_quote": planted["quote"]})

    # P3 C-NEW: 'new' recomputed against the version this run WROTE instead of the one it read.
    store = VStore(ROOT / "runs" / "memory", "memory")
    v_read = rep["s0"]["mem_v_read"]
    v_written = max(w["memory"]["written"] for w in rep["workers"] if w["memory"] and w["memory"].get("written"))
    doc_written, _ = store.load_version(v_written)
    doc_read, _ = store.load_version(v_read)
    newc = [x for x in claims if x["claim"] == "new" and x["value"].startswith("new_since")]
    # the wrong generator: against v_written every posting is already 'seen'
    wrong = [dict(x, value="seen") for x in newc
             if x["id"] in doc_written["boards"][x["board"]]["postings"]]
    caught = sum(1 for x in wrong if checks.c_new(x, doc_read)["verdict"] == "fail")
    out["plants"].append({"plant": f"P3 'new' computed against v{v_written} (written) instead of v{v_read} (read)",
                          "check": "C-NEW", "wrong_claims": len(wrong), "caught": caught,
                          "real_new_claims": len(newc)})
    (run_dir / "PLANTED-checks.json").write_text(json.dumps(out, indent=1))
    for p in out["plants"]:
        print(p["check"], "|", p["plant"], "| caught:", p["caught"])
    print("P1 mismatches:", out["plants"][0]["mismatches"], "| control (unplanted):", out["plants"][0]["control_unplanted"])


if __name__ == "__main__":
    main()
