"""Re-check a saved run's kept postings under the current (v1.3) pay and sponsorship rules.

    python3 recheck.py runs/2026-11-30T144719Z_day2

Reads only that run's saved raw files, verdicts, and checks. Nothing is fetched and the run is not changed.
Writes runs/<UTC>_recheck_v1.3/recheck.json and recheck.md: for each kept posting, the pay and sponsorship
claims as that run published them (v1.2 rules) next to the v1.3 claims, and C3 on the v1.3 quotes.
"""
import datetime as dt
import gzip
import json
import sys

import adapters
import checks
import claims_step
from policy import Policy
from tools import Tools


def main(run):
    tools = Tools(Policy())
    verdicts = json.loads(tools.read_text(f"{run}/verdicts.json"))
    old = json.loads(tools.read_text(f"{run}/checks.json"))["facts"]
    rows = []
    for key, v in verdicts.items():
        if v["verdict"] != "keep":
            continue
        system, token, pid = key.split("/", 2)
        raw = f"{run}/raw/{system}_{token}.json.gz"
        [p] = [p for p in adapters.parse({"system": system}, gzip.decompress(tools.read_bytes(raw))) if str(p["id"]) == pid]
        new_pay, new_spon = checks.pay_claim(p), checks.sponsorship_claim(p)
        quotes = [a["quote"] for a in new_pay.get("amounts", [])] + ([new_spon["quote"]] if new_spon.get("quote") else [])
        rows.append({"key": key, "title": p["title"], "raw": raw,
                     "pay_v1_2": old[key]["pay"], "pay_v1_3": new_pay,
                     "sponsorship_v1_2": old[key]["sponsorship"], "sponsorship_v1_3": new_spon,
                     "c3_v1_3": {q: "pass" if claims_step.found(q, p) else "fail" for q in quotes}})
    stamp = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H%M%SZ")
    out = f"runs/{stamp}_recheck_v1.3"
    tools.make_run_dir(out)
    tools.write_text(f"{out}/recheck.json", json.dumps({"rechecked_run": run, "rows": rows}, indent=1) + "\n")

    def show(c):
        if c.get("amounts"):
            return ", ".join(f"`{a['quote']}`" for a in c["amounts"])
        return f"{c['status']}" + (f": `{c['quote']}`" if c.get("quote") else "")
    md = [f"# Re-check of `{run}` under PLAN v1.3 ({stamp})", "",
          "The same saved raw files and the same kept postings. Only the pay and sponsorship rules changed.", "",
          "| Posting | Pay as published (v1.2) | Pay under v1.3 | Sponsorship as published (v1.2) | Sponsorship under v1.3 | C3 on v1.3 quotes |",
          "|---|---|---|---|---|---|"]
    for r in rows:
        md.append(f"| {r['title']} | {show(r['pay_v1_2'])} | {show(r['pay_v1_3'])} | {show(r['sponsorship_v1_2'])} | "
                  f"{show(r['sponsorship_v1_3'])} | {', '.join(r['c3_v1_3'].values()) or '—'} |")
    tools.write_text(f"{out}/recheck.md", "\n".join(md) + "\n")
    print(out)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
