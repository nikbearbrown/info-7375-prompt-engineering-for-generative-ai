"""Re-apply S6 to a run's saved Claude readings and raw files, offline (no fetch, no Claude call).

    python -B scripts/recheck_s6.py <run id> <label>
Used after PLAN.md section 10, entry R (reopened checks): the same inputs, the old statuses (as the run
recorded them) and the new ones. Writes out/runs/<run id>/recheck_s6_<label>.json and prints a table.
"""
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from agent4 import evidence, policy, providers  # noqa: E402


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    run_id, label = sys.argv[1], sys.argv[2]
    d = policy.OUT / "runs" / run_id
    rows, old_c, new_c = [], Counter(), Counter()
    for n in ("A", "B"):
        w = json.loads((d / f"worker_{n}.json").read_text(encoding="utf-8"))
        raws = {}
        for key, b in w["boards"].items():
            if b.get("raw"):
                ats, board = key.split(":", 1)
                data = json.loads((policy.ROOT / b["raw"]).read_bytes())
                raws.update({p["id"]: (p, j) for p, j in zip(providers.parse(ats, data, board),
                                                              data if ats == "lever" else data["jobs"])})
        for pid, c in w["claims"].items():
            rd = (w.get("readings") or {}).get(pid, {}).get("reading")
            if not rd:
                continue
            p, raw = raws[pid]
            ats = pid.split(":")[0]
            new = {"remote": evidence.check_remote(rd["remote"], raw, ats),
                   "sponsorship": evidence.check_sponsorship(rd["sponsorship"], p["content_text"]),
                   "pay": evidence.check_pay(rd["pay"], p["content_text"], raw, ats)}
            for k, v in new.items():
                old = c["claims"][k]["status"]
                old_c[(k, old)] += 1
                new_c[(k, v["status"])] += 1
                rows.append({"posting_id": pid, "title": c["title"], "claim": k, "old": old, "new": v["status"],
                             "check": v["check"], "check_value": v["check_value"], "why": v["why"]})
    out = {"run_id": run_id, "label": label, "rows": rows,
           "old": {f"{k}.{s}": n for (k, s), n in sorted(old_c.items())},
           "new": {f"{k}.{s}": n for (k, s), n in sorted(new_c.items())}}
    policy.write_bytes(d / f"recheck_s6_{label}.json", (json.dumps(out, indent=1, ensure_ascii=False) + "\n").encode("utf-8"))
    print("before:", out["old"])
    print("after: ", out["new"])
    for r in rows:
        if r["old"] != r["new"]:
            print(f"  changed: {r['claim']:11} {r['old']} -> {r['new']}  {r['title'][:40]}  ({r['check']}: {str(r['check_value'])[:70]})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
