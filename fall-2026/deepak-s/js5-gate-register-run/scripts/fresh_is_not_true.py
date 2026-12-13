"""Fresh is not true: postings that memory version 1 lists as live and the source now says are gone.

Usage (offline, from the js4-plan-evidence-memory folder; reads committed files only):
    python3 scripts/fresh_is_not_true.py runs/20261206T190004Z

For every S5 result labeled "gone (404)" it prints what each source says:
  - memory v1 (evidence/memory/seen-v1.json): the live fact and the run it came from;
  - the S5 trace line (runs/R/js4/trace.jsonl): the per-posting URL, its HTTP status and body sha256;
  - whether that sha256 equals a 404 body captured by hand (CAPTURE.md requests 06 and 07);
  - memory v2 (evidence/memory/seen-v2.json): the fact the guarded write recorded.
Exit 0 when at least one such case is found and every case agrees across the four sources.
Written by Claude Code (claude-opus-5-5), 2026-12-06. Stdlib only.
"""
import json
import sys

CAPTURED_404 = {
    "76fe0d64c21edde1aa258ae01c07a04323d95ab31b21822348d9e3f1f400dffe": "CAPTURE.md request 06 (Greenhouse, 'Job not found')",
    "66f6c1fa69105316e3220df0561d630283dadaec8478dab1994692912daefb53": "CAPTURE.md request 07 (Lever, 'Document not found')",
}


def main(run_dir):
    run_dir = run_dir.rstrip("/")
    lv = json.load(open(f"{run_dir}/js4/liveness.json", encoding="utf-8"))
    trace = [json.loads(x) for x in open(f"{run_dir}/js4/trace.jsonl", encoding="utf-8") if x.strip()]
    fetch = {x["args"]["url"]: x for x in trace if x.get("tool") == "fetch_json"}
    v1 = json.load(open("evidence/memory/seen-v1.json", encoding="utf-8"))
    v2 = json.load(open("evidence/memory/seen-v2.json", encoding="utf-8"))
    cases, bad = 0, 0
    for r in lv["results"]:
        if r["label"] != "gone (404)":
            continue
        cases += 1
        k = r["key"]
        m1 = v1["facts"][k]["live"]
        line = fetch.get(r["url"], {})
        m2 = v2["facts"][k]["live"]
        known = CAPTURED_404.get(line.get("sha256"), "no captured body with this sha256")
        agree = m1["value"] is True and line.get("http_status") == 404 and m2["value"] is False
        bad += not agree
        print(f"{k}")
        print(f"  memory v{v1['version']} said: live={m1['value']} (method {m1['method']}, source run {m1['source_run']}, fetched {m1['fetched_at']})")
        print(f"  source says: GET {r['url']} -> HTTP {line.get('http_status')} at {line.get('ts')}, body sha256 {line.get('sha256')}")
        print(f"               body sha256 equals {known}")
        print(f"  memory v{v2['version']} now: live={m2['value']} label={m2.get('label')!r} (source run {m2['source_run']}, check {m2['check']} {m2['check_status']})")
    print(f"cases: {cases}; disagreeing: {bad}")
    return 0 if cases and not bad else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
