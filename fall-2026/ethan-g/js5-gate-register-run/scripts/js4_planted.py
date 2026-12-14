"""JS4 planted error (PLAN.md section 9). SEEDED: copies the real run's claims.json to out/seeded/planted/, changes new_total to
99, and runs S8 and S9 on it. S8 must mark it a mismatch BY KEY, and S9 must refuse to write the report.

    /usr/bin/python3 -B scripts/js4_planted.py --run 2026-12-06
"""
import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from jsagent import js4claims, js4edges, memory  # noqa: E402

OUT = ROOT / "out" / "seeded" / "planted"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", required=True)
    a = ap.parse_args()
    run = ROOT / "out" / a.run
    if OUT.exists():
        sys.exit(f"refused: {OUT} exists")
    OUT.mkdir(parents=True)
    claims = json.loads((run / "claims.json").read_text())
    c = next(x for x in claims["claims"] if x["key"] == "new_total")
    true_value, c["value"] = c["value"], 99
    claims["run"] = "SEEDED-planted (copy of " + claims["run"] + ")"
    (OUT / "claims.json").write_text(json.dumps(claims, indent=1, sort_keys=True) + "\n")
    lines = [json.loads(l) for w in ("W-G", "W-L") for l in (run / f"liveness_{w}.jsonl").read_text().splitlines()]
    day1_version = json.loads((run / "run_A.json").read_text())["day1_version"]
    day1_doc = js4edges.version_doc(ROOT / "memory", day1_version)
    doc = memory.Store(ROOT / "memory").read()[1]
    checks = js4claims.check(claims, ROOT / "snapshot" / "2026-11-25", ROOT / "snapshot" / a.run, lines, day1_doc, doc)
    (OUT / "checks.json").write_text(json.dumps({k: checks[k] for k in ("gate_ok", "mismatches")}, indent=1) + "\n")
    try:
        js4claims.report(claims, checks)
        refused = None
    except js4claims.ReportRefused as e:
        refused = str(e)
    result = {"SEEDED": True, "planted": {"key": "new_total", "claim": 99, "true_value": true_value},
              "gate_ok": checks["gate_ok"], "mismatches": checks["mismatches"], "report_refused": refused,
              "verdict": {"caught by key": any(m["key"] == "new_total" for m in checks["mismatches"]),
                          "report refused": refused is not None,
                          "nothing else mismatched": [m["key"] for m in checks["mismatches"]] == ["new_total"]}}
    (OUT / "result.json").write_text(json.dumps(result, indent=1) + "\n")
    print(json.dumps(result["verdict"], indent=1), "\nrecount:", true_value, " claim: 99")
    sys.exit(0 if all(result["verdict"].values()) else 1)


if __name__ == "__main__":
    main()
