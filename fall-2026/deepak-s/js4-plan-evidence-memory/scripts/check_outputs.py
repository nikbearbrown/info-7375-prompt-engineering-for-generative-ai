"""Print the S7 check outputs of a run: counts per claim, check and status, and examples.

Usage (offline, from the js4-plan-evidence-memory folder):
    python3 scripts/check_outputs.py runs/20261206T190004Z

Reads runs/R/js4/checks.json and runs/R/js4/claims.jsonl (committed). Examples are the first ones
in key order, not chosen by hand. Written by Claude Code (claude-opus-5-5), 2026-12-06.
"""
import json
import sys


def main(run_dir, per=3):
    run_dir = run_dir.rstrip("/")
    ck = json.load(open(f"{run_dir}/js4/checks.json", encoding="utf-8"))
    claims = {(c["key"], c["claim"]): c for c in map(json.loads, open(f"{run_dir}/js4/claims.jsonl", encoding="utf-8"))}
    counts = {}
    for r in ck["results"]:
        k = (r["claim"], r["producer"], r["check"], r["status"])
        counts[k] = counts.get(k, 0) + 1
    print(f"# S7 check outputs for {run_dir} ({len(ck['results'])} claim checks)")
    print("claim | producer | check | status | count")
    for k in sorted(counts):
        print(" | ".join(map(str, k)) + f" | {counts[k]}")
    print(f"\n# recount: ok={ck['recount']['ok']}")
    for i in ck["recount"]["items"]:
        print(f"  {'ok ' if i['ok'] else 'BAD'} {i['what']}: trace {i['trace_says']} / summary {i['summary_says']}")
    for claim, status in (("pay", "pass"), ("pay", "fail"), ("sponsorship", "pass"), ("sponsorship", "fail"),
                          ("remote", "fail"), ("gone", "pass")):
        rows = sorted((r for r in ck["results"] if r["claim"] == claim and r["status"] == status), key=lambda r: r["key"])
        print(f"\n# {claim} {status}: {len(rows)} (first {min(per, len(rows))} by key)")
        for r in rows[:per]:
            c = claims.get((r["key"], claim), {})
            quote = c.get("quote")
            print(f"  {r['key']}: value={r['value']!r}; {r['check']}: {r['detail']}")
            if quote:
                print(f"    quote (data): {quote[:220]!r}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
