"""The claim-to-evidence graph, recomputed (CLAIMS.md). New in JS5.

    python3 -m js5.claims_check            # reads claims/claims.json, writes out/claims/graph.json + prints a table
    python3 -m js5.claims_check --mermaid  # the graph for CLAIMS.md

Each claim names an evaluator and the record(s) it reads. The evaluator recomputes the value from the
record on disk; it never reads a report or another claim (no circular support). Status:
  supported     the record exists and the recomputed value equals the claimed value
  contradicted  the record exists and disagrees
  unsupported   no record (missing file, no evaluator, or the evaluator is "none")
  removed       an orphan taken out of the report; kept here with the reason
"""
import argparse
import glob
import json
import os
import subprocess
import sys

from js5.common import HERE, dumps, load_json, make_policy
from js5.fingerprint import fingerprint


def _p(rel):
    return os.path.join(HERE, rel)


def _jsonl(rel):
    with open(_p(rel), encoding="utf-8") as f:
        return [json.loads(l) for l in f if l.strip()]


def live_skip_rate(run):
    d = _jsonl(f"{run}/decisions.jsonl")
    return round(sum(x["outcome"] == "skip" for x in d) / len(d), 4)


def live_count(run, outcome=None, stage=None):
    return sum((outcome is None or x["outcome"] == outcome) and (stage is None or x.get("stage") == stage)
               for x in _jsonl(f"{run}/decisions.jsonl"))


def eval_value(file, key):
    rows = load_json(_p(file))["rows"]
    if key == "skip_rate":
        return round(sum(r["agent"] == "skip" for r in rows) / len(rows), 4)
    if key == "leaks":
        return sum(r["result"] == "LEAK" for r in rows)
    if key == "misses":
        return sum(r["result"] == "MISS" for r in rows)
    if key == "dead_gone_by_fresh_get":
        return sum(r["category"] == "dead" and r.get("liveness", {}).get("status") == "gone"
                   and r["liveness"]["how"].startswith("fresh GET") for r in rows)
    if key == "leak_stages":
        return sorted({r["stage"] for r in rows if r["result"] == "LEAK"})
    if key == "synthetic_leaks":
        return sum(r["result"] == "LEAK" and r["category"] not in ("hand_labelled", "dead") for r in rows)
    raise KeyError(key)


def t0_all_live(proposal):
    return all(i["liveness_t0"]["status"] == "live" for i in load_json(_p(proposal))["items"])


def t0_independent_count(proposal):
    return sum(i["liveness_t0"]["check"].startswith("per-job GET") for i in load_json(_p(proposal))["items"])


def proposal_fingerprint_ok(proposal):
    p = load_json(_p(proposal))
    return fingerprint(p) == p["fingerprint"]


def proposal_items(proposal):
    return len(load_json(_p(proposal))["items"])


def latest(pattern):
    files = sorted(glob.glob(_p(pattern)))
    return os.path.relpath(files[-1], HERE) if files else None


def a9_all_live_at_use(pattern):
    """Every approved item live and unchanged at the time of use: needs an export record from js5.act."""
    f = latest(pattern)
    if not f:
        raise FileNotFoundError(pattern)
    rec = load_json(_p(f))
    return rec.get("counts") is True and all(r["status"] == "live" and not r.get("changed") for r in rec["fresh"].values())


def approval_by(pattern):
    f = latest(pattern)
    if not f:
        raise FileNotFoundError(pattern)
    return load_json(_p(f))["by"]


def tests_pass():
    r = subprocess.run([sys.executable, "-m", "unittest", "discover", "-s", "tests", "-t", "."], cwd=HERE,
                       capture_output=True, text=True)
    last = [l for l in r.stderr.splitlines() if l.startswith("Ran ")]
    return {"ok": r.returncode == 0, "ran": last[-1] if last else None}


def demo_steps(pattern):
    f = latest(pattern)
    if not f:
        raise FileNotFoundError(pattern)
    return [s["approval_counts"] for s in load_json(_p(f))["steps"]]


EVALUATORS = {k: v for k, v in globals().items() if callable(v) and not k.startswith("_") and k not in
              ("main", "check", "latest", "load_json", "dumps", "make_policy", "fingerprint")}


def check(claims):
    out = []
    for c in claims:
        r = dict(c)
        if c.get("status") == "removed":
            out.append(r)
            continue
        ev = c.get("evaluator")
        if not ev or ev == "none" or ev not in EVALUATORS:
            r.update(status="unsupported", recomputed=None, why="no record names this claim")
            out.append(r)
            continue
        try:
            val = EVALUATORS[ev](**c.get("args", {}))
        except (FileNotFoundError, KeyError) as e:
            r.update(status="unsupported", recomputed=None, why=f"record missing: {e}")
            out.append(r)
            continue
        if isinstance(val, dict) and "ok" in val:
            r.update(recomputed=val, status="supported" if val["ok"] == c["expect"] else "contradicted")
        else:
            r.update(recomputed=val, status="supported" if val == c["expect"] else "contradicted")
        out.append(r)
    return out


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--mermaid", action="store_true")
    a = ap.parse_args(argv)
    claims = load_json(_p("claims/claims.json"))["claims"]
    res = check(claims)
    make_policy().write_bytes(_p("out/claims/graph.json"), dumps({"claims": res}))
    if a.mermaid:
        print("graph LR")
        for r in res:
            node = f'  {r["id"]}["{r["id"]}: {r["status"]}"]'
            print(node)
            for e in r.get("records", []):
                print(f'  {r["id"]} --> {e.replace("/", "_").replace(".", "_").replace("-", "_").replace("*", "x")}["{e}"]')
        return 0
    for r in res:
        print(f'{r["id"]:4} {r["status"]:13} {str(r.get("recomputed"))[:40]:40} {r["claim"][:70]}')
    return 1 if any(r["status"] == "contradicted" for r in res) else 0


if __name__ == "__main__":
    sys.exit(main())
