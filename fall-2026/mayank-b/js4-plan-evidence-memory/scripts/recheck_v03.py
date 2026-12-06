#!/usr/bin/env python3
"""PLAN §10 change 1 (v0.3): re-check the SAVED claims of the day-1 and day-2 runs with the v0.3 checker.

Offline. No network, no Claude calls, no writes to state/. For each run and watcher it:
  1. reads the S2 observations in trace.jsonl, loads each saved raw list response (day 1: the JS3 replay
     files; day 2: runs/<run>/<W>/raw/*.json.gz) and refuses to go on if its SHA-256 differs from the trace;
  2. rebuilds the postings exactly as S3 did (jsa.boards.parse), and the structured pay from liveness.json as S7 did;
  3. runs checks.check_all with the CURRENT config/claim-rules.json and src/js4/readings.py on each saved claim
     in claims.jsonl (the claims are Claude's day-1/day-2 answers, unchanged);
  4. compares every verdict with the run's own checks.jsonl (the v0.2 checker, as it ran).
Writes runs/<run>/<W>/checks-v0.3.jsonl and runs/recheck-v0.3/report.json + report.md.
The original checks.jsonl, reports and memory are left exactly as they ran.
"""
import gzip
import hashlib
import json
import sys
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE / "src"))
from js4 import checks, memory, policy  # noqa: E402
from jsa import boards  # noqa: E402

RUNS = ["2026-11-30T10-26-58Z-day1-replay", "2026-11-30T10-28-55Z-day2-live-p1"]
WATCHERS = ["W-GH", "W-AS"]
UNCHANGED = ("location", "remote")  # v0.3 touched only sponsorship rules and the money regex


def jl(p: Path):
    return [json.loads(x) for x in p.read_text().splitlines() if x.strip()]


def raw_body(wdir: Path, rel: str) -> bytes:
    p = (wdir / rel) if not rel.startswith("../") else (HERE / rel)
    if not p.exists() and (HERE / rel).exists():
        p = HERE / rel
    data = p.read_bytes()
    return gzip.decompress(data) if p.suffix == ".gz" else data


def rawjobs_for(wdir: Path) -> dict:
    out = {}
    for ev in jl(wdir / "trace.jsonl"):
        if ev.get("step") != "S2" or ev.get("event") != "observation" or ev.get("kind") != "ok":
            continue
        body = raw_body(wdir, ev["raw"])
        if hashlib.sha256(body).hexdigest() != ev["sha256"]:
            raise SystemExit(f"REFUSED: {ev['raw']} does not match the SHA-256 in {wdir}/trace.jsonl")
        ats, slug = ev["board"].split("/", 1)
        raw = {str(j["id"]): j for j in json.loads(body.decode("utf-8"))["jobs"]}
        for j in boards.parse(ats, body):
            out[memory.key(ev["board"], j["id"])] = (dict(j, ats=ats, board=ev["board"]), raw[j["id"]])
    return out


def pay_struct_for(wdir: Path) -> dict:
    out = {}
    for lv in json.loads((wdir / "liveness.json").read_text()):
        pr = lv.get("pay_input_ranges")
        if pr:
            p = pr[0]
            out[memory.key(lv["board"], lv["id"])] = {"min": (p["min_cents"] or 0) / 100, "max": (p["max_cents"] or 0) / 100,
                                                      "currency": p.get("currency_type"), "source": "detail-get pay_input_ranges"}
    return out


def main() -> int:
    rules = json.loads((HERE / "config/claim-rules.json").read_text())
    started = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    report = {"what": "PLAN §10 change 1: saved claims re-checked offline with checker v0.3 (claim-rules "
                      f"{rules['version']} + readings.py money regex). No network, no Claude, no state writes.",
              "ran_at": started, "runs": {}, "changed": []}
    for run in RUNS:
        report["runs"][run] = {}
        for w in WATCHERS:
            wdir = HERE / "runs" / run / w
            rj, pay = rawjobs_for(wdir), pay_struct_for(wdir)
            old = {(r["key"], r["field"]): r for r in jl(wdir / "checks.jsonl")}
            rows = []
            for c in jl(wdir / "claims.jsonl"):
                if c.get("claims") is None:
                    continue
                posting, raw = rj[c["key"]]
                for chk in checks.check_all(c["claims"], posting, raw, rules, pay.get(c["key"])):
                    before = old[(c["key"], chk["field"])]["verdict"]
                    row = {"key": c["key"], "claim_file": c["file"], "field": chk["field"], "claim": c["claims"][chk["field"]],
                           "verdict_v0.2": before, "verdict": chk["verdict"], "evidence": chk["evidence"]}
                    rows.append(row)
                    if before != chk["verdict"]:
                        if chk["field"] in UNCHANGED:
                            raise SystemExit(f"REFUSED: {chk['field']} changed for {c['key']}, but v0.3 did not touch it")
                        report["changed"].append({"run": run, "watcher": w, "key": c["key"], "title": posting.get("title"),
                                                  "field": chk["field"], "claim_value": _short(c["claims"][chk["field"]]),
                                                  "v0.2": before, "v0.3": chk["verdict"]})
            if len(rows) != len(old):
                raise SystemExit(f"REFUSED: {wdir}: {len(rows)} rechecked rows vs {len(old)} in checks.jsonl")
            policy.write_text(HERE, f"runs/{run}/{w}/checks-v0.3.jsonl",
                              "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), run_id=run)
            count = lambda key: {f: dict(Counter(r[key] for r in rows if r["field"] == f)) for f in ("location", "remote", "sponsorship", "pay")}
            report["runs"][run][w] = {"claims": len(rows) // 4, "v0.2": count("verdict_v0.2"), "v0.3": count("verdict")}
    policy.write_text(HERE, "runs/recheck-v0.3/report.json", json.dumps(report, indent=1, ensure_ascii=False) + "\n", run_id="recheck-v0.3")
    policy.write_text(HERE, "runs/recheck-v0.3/report.md", render(report), run_id="recheck-v0.3")
    print(render(report))
    return 0


def _short(claim):
    if "value" in claim:
        return claim["value"]
    return {k: claim.get(k) for k in ("min", "max", "currency", "period")}  # pay claims carry min/max at the top


def render(rep) -> str:
    out = [f"# Recheck of saved claims with checker v0.3 (PLAN §10 change 1)\n",
           f"Ran {rep['ran_at']} by `python3 -I scripts/recheck_v03.py`. {rep['what']}\n",
           "| Run | Watcher | Field | v0.2 (as it ran) | v0.3 (recheck) |", "|---|---|---|---|---|"]
    for run, ws in rep["runs"].items():
        for w, s in ws.items():
            for f in ("sponsorship", "pay", "location", "remote"):
                a, b = s["v0.2"][f], s["v0.3"][f]
                fmt = lambda d: ", ".join(f"{k} {v}" for k, v in sorted(d.items()))
                out.append(f"| {run.split('Z-')[1]} | {w} | {f} | {fmt(a)} | {fmt(b)}{'' if a == b else ' **(changed)**'} |")
    out += ["", f"## Verdicts that changed ({len(rep['changed'])})\n", "| Run | Posting | Field | Claude's value | v0.2 | v0.3 |", "|---|---|---|---|---|---|"]
    for c in rep["changed"]:
        out.append(f"| {c['run'].split('Z-')[1]} | `{c['key']}` {c['title']} | {c['field']} | `{json.dumps(c['claim_value'], ensure_ascii=False)}` | {c['v0.2']} | {c['v0.3']} |")
    out += ["", "## Read this before counting the changes", "",
            "- **Pay `supported` checks the amounts only, not the period.** Anthropic Fellows `5183051008`: Claude's 4615 USD "
            "is right, but Claude said the period was \"not stated\" and the text says \"per week\" (hand-check H2). PLAN §10 keeps the period unchecked.",
            "- **Sponsorship `unverifiable` is not a pass.** The Fellows posting says both \"We do sponsor visas!\" and \"not currently "
            "able to sponsor visas for fellows\". v0.3 reads that as mixed and sends it to Mayank (H1), instead of calling Claude wrong.",
            "- **One pay contradiction is left on day 2:** HubSpot `7774493` prints \"€132,82 — €172,67 EUR\" (malformed as printed, hand-check H6). "
            "Claude said null, and the checker read 132 and 172. v0.3 deliberately doesn't guess which number the employer meant.",
            "- Location and remote didn't change; the script refuses to run if they do. The 13 remote contradictions are decision E2 (report only).",
            "- The day-1 and day-2 runs, their checks.jsonl and memory are left as they ran under v0.2. This is a recheck, not a re-run."]
    return "\n".join(out) + "\n"


if __name__ == "__main__":
    raise SystemExit(main())
