"""Post-freeze, after review REVIEW-2026-12-09 (F10): assess every posting whose latest status
in JS4 day-2 memory v3 is "live", one single-posting proposal each, in synthetic-test mode.

Machine decision only: build() and the gate's own reason list (proposal.all_reasons, decision.decide).
No packet is saved, no approval or decision record is created, nothing is executed or written,
except this script's two result files in this folder. No code under agent/, checks/ or config/ is
changed; the build hash is recorded before and after.

Run from js5-gate-register-run/:
  .venv/bin/python evidence/post-review/f10-day2-sweep/run_sweep.py
"""

import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))

from agent.gate import SYNTHETIC, approved_dir, buildhash  # noqa: E402
from agent.gate.__main__ import _block_network  # noqa: E402
from agent.gate.clock import SystemClock, format_utc  # noqa: E402
from agent.gate.decision import decide  # noqa: E402
from agent.gate.proposal import all_reasons, build, load_config, new_request, resolve_postings  # noqa: E402

OUT = Path(__file__).resolve().parent
LABEL = ("POST-FREEZE, AFTER REVIEW REVIEW-2026-12-09 (F10). Synthetic-test mode, machine decision only: "
         "no packet saved, no approval, no execute, no write. Not part of the frozen manifest or the 24-case rate.")


def eligibility_bucket(detail: str) -> str:
    for gate in ("G1", "G2", "G3", "G4", "G5"):
        if detail.startswith(gate):
            return f"eligibility_fail:{gate}"
    if "below keep threshold" in detail:
        return "eligibility_fail:score"
    return "eligibility_fail:other"


def main() -> int:
    _block_network()
    if (OUT / "results.json").exists():
        print("results.json exists; this run is kept", file=sys.stderr)
        return 2
    config = load_config(ROOT)
    memory_path = ROOT / config["status_store"]["path"]
    memory = json.loads(memory_path.read_text(encoding="utf-8"))
    keys = sorted(k for k, v in memory["postings"].items() if (v.get("status") or {}).get("value") == "live")
    build_before = buildhash.compute(ROOT)["hash"]
    now = SystemClock().now()
    rows, errors = [], []
    for i, key in enumerate(keys):
        pid = f"post-review-f10-{i:04d}"
        try:
            spec = resolve_postings(ROOT, [key])[0]
            req = new_request(proposal_id=pid, revision=1, run_id="run-post-review-f10", mode=SYNTHETIC,
                              destination=f"{approved_dir(SYNTHETIC)}/{pid}.json", persona=config["persona"]["path"],
                              postings=[spec])
            built = build(ROOT, req)
            machine = decide(all_reasons(ROOT, built, now))
        except Exception as err:  # noqa: BLE001 - recorded as a harness error, never as a skip
            errors.append({"key": key, "error": f"{type(err).__name__}: {err}"})
            continue
        posting = (built["body"] or {}).get("postings") or [{}]
        rows.append({"key": key, "title": posting[0].get("title"), "decision": machine["decision"],
                     "primary": machine["primary"],
                     "reasons": [{"code": r["code"], "decision": r["decision"], "detail": r.get("detail")}
                                 for r in machine["reasons"]],
                     "sponsorship": (posting[0].get("sponsorship") or {}).get("assessment")})
    build_after = buildhash.compute(ROOT)["hash"]

    counts = Counter(r["decision"] for r in rows)
    blocked = sum(counts[d] for d in ("refuse", "defer", "escalate"))
    primary = Counter(code for r in rows for code in r["primary"])
    every_reason = Counter()
    for r in rows:
        seen = set()
        for x in r["reasons"]:
            code = eligibility_bucket(x["detail"] or "") if x["code"] == "eligibility_fail" else x["code"]
            seen.add(code)
        every_reason.update(seen)
    allows = [r for r in rows if r["decision"] == "allow"]
    summary = {
        "label": LABEL,
        "run_at_utc": format_utc(now),
        "memory": {"path": config["status_store"]["path"], "version": memory.get("version"),
                   "postings_total": len(memory["postings"]), "live": len(keys)},
        "build_hash_before": build_before, "build_hash_after": build_after,
        "assessed": len(rows), "harness_errors": errors,
        "decision_counts": {d: counts.get(d, 0) for d in ("allow", "refuse", "defer", "escalate")},
        "skip_rate": {"numerator": blocked, "denominator": len(rows),
                      "value": round(blocked / len(rows), 4) if rows else None},
        "primary_reason_counts": dict(primary.most_common()),
        "postings_with_reason": dict(every_reason.most_common()),
        "allow_sponsorship": dict(Counter(r["sponsorship"] for r in allows)),
        "allows": [{"key": r["key"], "title": r["title"], "sponsorship": r["sponsorship"]} for r in allows],
    }
    (OUT / "decisions.jsonl").write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows),
                                         encoding="utf-8")
    (OUT / "results.json").write_text(json.dumps(summary, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({k: summary[k] for k in ("memory", "assessed", "decision_counts", "skip_rate",
                                               "primary_reason_counts", "postings_with_reason", "allow_sponsorship",
                                               "build_hash_before", "build_hash_after")}, indent=2))
    print("harness errors:", len(errors))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
