"""PLAN v1.2 §11: S7 + S8 on the top 8 NEW postings by filter score (shortlisted or not), from a saved run. No network,
no memory write.   Run:  python3 -m js4.claims_run --run day2   ->  out/<run>/claims_v12/, out/<run>/verification_v12.json"""
import argparse, gzip, json, sys
from pathlib import Path
from js4.policy import Policy
from js4.filter import load_filter, evaluate
from js4 import claims, verify
from js4.diff import board_of

ROOT = Path(__file__).resolve().parent.parent


def check(p, c):
    return {"location": verify.check_location(c["location"], p.get("location")),
            "remote": verify.check_remote(c["remote"], p.get("location"), p["text"]),
            "work_authorization": verify.check_work_auth(c["work_authorization"], p["text"], sentence_check=True),
            "pay": verify.check_pay(c["pay"], p["text"], sentence_check=True)}


def main(argv=None):
    ap = argparse.ArgumentParser(); ap.add_argument("--run", required=True); a = ap.parse_args(argv)
    pol = Policy(ROOT); run = a.run; bud = json.loads((ROOT / "budgets.json").read_text())
    today = {}
    for w in ("A", "B"):
        with gzip.open(ROOT / f"data/{run}/corpus_{w}.jsonl.gz", "rt", encoding="utf-8") as f:
            for line in f: p = json.loads(line); today[p["id"]] = p
    diff = json.loads((ROOT / f"out/{run}/diff.json").read_text())
    cfg = load_filter(ROOT / "filters/filter_v1.2.json")
    ds = claims.order([evaluate(today[pid], cfg) for pid in diff["new"]])
    picked = ds[: bud["claude_calls_per_run"]]
    out, spent, last = [], 0.0, 0.0
    for d in picked:
        if not claims.may_call(spent, last, bud["claude_max_cost_usd_per_run"]): print("cost cap: stop"); break
        p = today[d["id"]]; rec = claims.ask(p); last = rec["cost_usd"] or 0; spent += last
        pp = pol.check_write(ROOT / f"out/{run}/claims_v12/{d['id'].replace(':', '_')}.json"); pp.parent.mkdir(parents=True, exist_ok=True)
        pp.write_text(json.dumps(rec, indent=1, ensure_ascii=False))
        r = {"id": d["id"], "title": p["title"], "filter_status": d["status"], "filter_score": d["score"], "label": "not shortlisted" if d["status"] != "kept" else "shortlisted",
             "structured_location": p.get("location"), "claude_date": rec["date"], "cost_usd": rec["cost_usd"], "claims": rec["claims"],
             "new": {"verdict": "supported" if d["id"] in diff["new"] else "contradicted", "check": f"memory v{diff['memory_version_read']} lookup (diff.json)"}}
        if rec["claims"]: r["checks"] = check(p, rec["claims"])
        else: r["parse"] = "reply did not parse as claims JSON"
        out.append(r)
        print(f"{d['id']:34s} score {d['score']:>2} ${last:.4f} " + (", ".join(f"{k}={v['verdict']}" for k, v in r.get('checks', {}).items()) or r.get("parse", "")), flush=True)
    pol.check_write(ROOT / f"out/{run}/verification_v12.json").write_text(json.dumps({"claude_spent_usd": round(spent, 4), "results": out}, indent=1, ensure_ascii=False))
    print(f"spent ${spent:.4f} on {len(out)} calls")
    return 0


if __name__ == "__main__": sys.exit(main())
