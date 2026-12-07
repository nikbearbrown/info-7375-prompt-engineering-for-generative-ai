"""Re-run the claim checks (C3, C4, C5) of a finished run with the CURRENT js4/checks.py, from that run's saved
Claude replies and saved board bytes. No network, no new Claude call. The run's own checks.jsonl and the memory
it wrote are NOT changed: the result goes to runs/<run>/recheck-<version>.md next to them.

    python3 -m js4.recheck runs/<run>
"""
import glob
import gzip
import json
import os
import sys

from js3 import textutil as tu
from js3.js2 import ats

from . import checks, claude, store


def recheck(run_dir):
    rows = []
    for w in ("G", "AL"):
        wd = os.path.join(run_dir, w)
        if not os.path.exists(os.path.join(wd, "checks.jsonl")):
            continue
        old = [json.loads(l) for l in open(os.path.join(wd, "checks.jsonl"), encoding="utf-8")]
        for f in sorted(glob.glob(os.path.join(wd, "claude", "*-summary-*.json"))):
            rec = json.load(open(f, encoding="utf-8"))
            pid = os.path.basename(f).split("-summary-", 1)[1][:-5]
            try:
                summ = claude.parse_json(rec["reply"])
            except (ValueError, TypeError):
                continue
            if claude.validate_summary(summ):
                continue
            key = next((c["key"] for c in old if c.get("key", "").endswith(":" + pid)), None)
            if not key:
                continue
            board = key.rsplit(":", 1)[0]
            src_ats = board.split(":")[0]
            body = gzip.open(os.path.join(wd, "raw", board.replace(":", "-") + ".json.gz")).read()
            data = json.loads(body)
            jobs = data if isinstance(data, list) else data["jobs"]
            raw = next(j for j in jobs if str(j["id"]) == pid)
            post = next(p for p in ats.parse(src_ats, body) if p["id"] == pid)
            text = tu.clean(post["content"])
            new = [checks.check_location(summ["location"], src_ats, raw, text),
                   checks.check_sponsorship(summ["sponsorship"], text),
                   checks.check_pay(summ["pay"], text, None)]
            for n in new:
                o = next((c for c in old if c.get("key") == key and c["check"] == n["check"]), None)
                rows.append({"key": key, "check": n["check"], "claim": n["claim"],
                             "v1": (o or {}).get("result"), "v_now": n["result"], "why_now": n["why"],
                             "sources_disagree": n.get("sources_disagree", False), "reply": os.path.relpath(f, run_dir),
                             "asked_utc": rec.get("asked_utc")})
    return rows


def main(argv=None):
    run_dir = (argv or sys.argv[1:])[0].rstrip("/")
    rows = recheck(run_dir)
    ch = [r for r in rows if r["v1"] != r["v_now"]]
    L = [f"# Re-check of `{os.path.basename(run_dir)}` with checks {checks.CHECKS_VERSION}\n",
         "Recomputed by `python3 -m js4.recheck` from this run's saved Claude replies (dates below) and saved board bytes. "
         "No network, no new Claude call. The run's `checks.jsonl` and the memory it wrote were **not** changed.\n",
         f"{len(rows)} claim checks recomputed; **{len(ch)} changed**.\n",
         "| posting | check | claim | as run | now | why now | employer disagrees with itself |", "|---|---|---|---|---|---|---|"]
    for r in rows:
        mark = " ⟵ changed" if r["v1"] != r["v_now"] else ""
        L.append(f"| `{r['key']}` | {r['check']} | {r['claim']} | {r['v1']} | **{r['v_now']}**{mark} | "
                 f"{r['why_now'].replace('|', '/')[:180]} | {'yes' if r['sources_disagree'] else ''} |")
    out = os.path.join(run_dir, f"recheck-{checks.CHECKS_VERSION}.md")
    store.write_text(out, "\n".join(L) + "\n")
    print(f"{len(rows)} recomputed, {len(ch)} changed -> {out}")
    for r in ch:
        print(f"  {r['key']} {r['check']}: {r['v1']} -> {r['v_now']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
