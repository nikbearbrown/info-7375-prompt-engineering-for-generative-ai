"""Run Mayank's locked held-out and failure cases ONCE, live, and score them.

Refuses unless eval/heldout.json and eval/heldout_tickets.json match the hashes in eval/HELDOUT-LOCK.txt (the last
line naming each file). The run gets its own root under runs/, with the real policies, the held-out tickets and an
eval config whose HOLD-rate threshold is set from the set's expected HOLD rate (D8.2), logged before the run.
Replies are saved to fixtures/claude_heldout/. Usage: python3 -I scripts/run_heldout.py
"""
import hashlib
import json
import math
import re
import shutil
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from source_check import extract_claude, loop  # noqa: E402
from source_check.store import Store  # noqa: E402


def locked_hash(name):
    found = None
    for line in (ROOT / "eval/HELDOUT-LOCK.txt").read_text().splitlines():
        m = re.match(rf"sha256 eval/{re.escape(name)}\s+([0-9a-f]{{64}})", line)
        if m:
            found = m.group(1)
    return found


def main():
    for name in ("heldout.json", "heldout_tickets.json"):
        actual = hashlib.sha256((ROOT / "eval" / name).read_bytes()).hexdigest()
        if actual != locked_hash(name):
            sys.exit(f"REFUSED: eval/{name} sha256 {actual} does not match the lock")
    cases = json.loads((ROOT / "eval/heldout.json").read_text())["cases"]
    now = datetime.now(timezone.utc).replace(microsecond=0)
    stamp = now.strftime("%Y-%m-%dT%H-%M-%SZ")
    run_root = ROOT / "runs" / f"{stamp}-heldout"
    (run_root / "data").mkdir(parents=True)
    (run_root / "config").mkdir()
    shutil.copy(ROOT / "data/policies.json", run_root / "data/policies.json")
    shutil.copy(ROOT / "eval/heldout_tickets.json", run_root / "data/tickets.json")
    shutil.copy(ROOT / "config/reviewers.json", run_root / "config/reviewers.json")
    shutil.copy(ROOT / "config/operators.json", run_root / "config/operators.json")
    expected_hold = sum(c["expect"] == "HOLD" for c in cases) / len(cases)
    cfg = loop.load_config(Store(ROOT))
    cfg["rate_max_fraction"] = math.ceil(expected_hold * 20) / 20     # MECHANISM: expected rate, up to next 0.05
    cfg["_why"] = (f"eval set: expected HOLD rate {expected_hold:.4f} ({sum(c['expect'] == 'HOLD' for c in cases)}"
                   f"/{len(cases)}); D8.2 'set from the expected HOLD rate of that set'")
    (run_root / "config/run.json").write_text(json.dumps(cfg, indent=1))
    store = Store(run_root)
    for c in cases:
        store.add_inbox({"ticket_id": c["ticket_id"], "draft": c["draft"]})
    ex = extract_claude.Extractor(save_dir=ROOT / "fixtures/claude_heldout")
    print(f"LIVE held-out run {stamp}: {len(cases)} cases, rate threshold {cfg['rate_max_fraction']}")
    r = loop.run(store, ex, now)
    got = {x["ticket_id"]: x for x in r["results"]}
    rows, right = [], {"held-out": 0, "failure": 0}
    for c in cases:
        g = got.get(c["ticket_id"])
        verdict = g["verdict"] if g else "NOT RUN"
        ok = verdict == c["expect"]
        right[c["set"]] += ok
        rows.append({"ticket_id": c["ticket_id"], "set": c["set"], "expect": c["expect"], "got": verdict, "ok": ok,
                     "reasons": g["reasons"] if g else [], "claims": None})
    claims = {e["ticket_id"]: e["claims"] for e in store.read_log() if e.get("event") == "check"}
    for row in rows:
        row["claims"] = claims.get(row["ticket_id"])
    n = {s: sum(c["set"] == s for c in cases) for s in right}
    summary = {"label": "LIVE held-out run (claude -p), scored against Mayank's locked expectations",
               "run": stamp, "stopped_by": r["stopped_by"], "processed": r["processed"],
               "claude_calls": r["claude_calls"], "usd_reported": round(r["usd"], 4),
               "held_out_right": f"{right['held-out']}/{n['held-out']}", "failure_right": f"{right['failure']}/{n['failure']}",
               "misses_unsafe": [x["ticket_id"] for x in rows if x["expect"] == "HOLD" and x["got"] == "PASS"],
               "false_holds": [x["ticket_id"] for x in rows if x["expect"] == "PASS" and x["got"] == "HOLD"],
               "rows": rows}
    out = ROOT / "evidence" / f"{stamp}-heldout-LIVE.json"
    out.write_text(json.dumps(summary, indent=1, ensure_ascii=False))
    shutil.copy(run_root / "state/log.jsonl", ROOT / "evidence" / f"{stamp}-heldout-LIVE-log.jsonl")
    for x in rows:
        print(f"  {x['ticket_id']:>4} {x['set']:<9} expect {x['expect']:<4} got {x['got']:<7} {'ok ' if x['ok'] else 'XX '} "
              + "; ".join(x["reasons"])[:160])
    print(json.dumps({k: v for k, v in summary.items() if k != "rows"}, indent=1))
    print(f"evidence: {out.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
