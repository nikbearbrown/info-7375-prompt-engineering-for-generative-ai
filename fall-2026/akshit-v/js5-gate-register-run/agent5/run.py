"""One supervised run: fetch, decide every posting, write the proposal for my review.

    python -B -m agent5.run
Order (cheap and certain first, Claude last):
  fetch 4 boards (JS2 loop, policy, budgets) -> filter v1.2 on every posting -> scope / filter / location skips
  -> live check at each remaining posting's own URL (cap LIVE_CAP) -> Claude reads the survivors (cap CLAUDE_CAP)
  -> eligibility.decide() for every posting -> proposal (top 25) -> out/proposals/<run id>.json
Writes out/runs/<run id>/run.json (trace, raw hashes, every decision) and the proposal. Never applies to anything.
"""
import hashlib
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

from agent5 import eligibility as el, evidence as ev, filter as flt, liveness, policy, proposal as prop
from agent5.fetch import LiveTransport
from agent5.loop import Board, Budget, run_loop

ROOT = Path(__file__).resolve().parent.parent
BOARDS = [Board("greenhouse", "figma"), Board("lever", "spotify"), Board("ashby", "snowflake"),
          Board("greenhouse", "no-such-board-js2")]
LIVE_CAP, CLAUDE_CAP = 20, 15


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    started = datetime.now(timezone.utc)
    run_id = f"{started:%Y%m%dT%H%M%SZ}"
    out = policy.OUT / "runs" / run_id

    def save_raw(board_key, attempt, body):
        return policy.write_bytes(out / "evidence" / f"{board_key.replace(':', '_')}_try{attempt}.json",
                                  body).relative_to(policy.ROOT).as_posix()

    loop = run_loop(BOARDS, LiveTransport(), {}, Budget(max_boards=5, max_requests=10, max_seconds=60), save_raw)
    raws = {e["board"]: e["raw"] for e in loop.trace if e["event"] == "request" and e.get("raw")}
    postings, raw_by_id, sources = [], {}, {}
    for key, ps in loop.postings.items():
        body = (policy.ROOT / raws[key]).read_bytes()
        sources[key] = {"raw": raws[key], "sha256": hashlib.sha256(body).hexdigest(), "postings": len(ps)}
        ats = key.split(":")[0]
        data = json.loads(body)
        idx = {str(j["id"]): j for j in (data if ats == "lever" else data["jobs"])}
        for p in ps:
            postings.append({**p, "board": key})
            raw_by_id[p["id"]] = idx[p["id"].rsplit(":", 1)[-1]]

    fres = {p["id"]: flt.apply(p, flt.CURRENT) for p in postings}
    # Who still needs the expensive checks: in scope, kept, not outside the US.
    need = [p for p in postings if p["board"] in el.SCOPE and fres[p["id"]]["verdict"] == "keep"
            and el.us_location(p, raw_by_id[p["id"]])[0] != "non_us"]
    need.sort(key=lambda p: (-fres[p["id"]]["score"], p["id"]))
    live = liveness.check([p["id"] for p in need], [], {}, LiveTransport(), cap=LIVE_CAP, deadline=float("inf"))
    template = (ROOT / "prompts" / "claims_v1.md").read_text(encoding="utf-8")
    readings, claude_used = {}, 0
    for p in need:
        if live[p["id"]]["label"] != "live" or el.citizenship_requirement(p["content_text"]):
            continue                      # dead, unchecked or escalated: a reading would change nothing
        if claude_used >= CLAUDE_CAP:
            break
        claude_used += 1
        readings[p["id"]] = ev.read_posting(p, template)
    decisions = [el.decide(p, raw_by_id[p["id"]], fres[p["id"]], live.get(p["id"]),
                           (readings.get(p["id"]) or {}).get("reading")) for p in postings]
    scope = {"boards": list(el.SCOPE), "run_date": started.date().isoformat(), "run_id": run_id}
    p = prop.build(decisions, run_id, scope, created=started)
    policy.write_bytes(policy.OUT / "proposals" / f"{run_id}.json",
                       (json.dumps(p, indent=1, ensure_ascii=False) + "\n").encode("utf-8"))
    rec = {"run_id": run_id, "started_utc": started.isoformat(timespec="seconds"),
           "loop": {"exit": loop.exit, "cause": loop.cause, "boards": loop.boards, "trace": loop.trace},
           "sources": sources, "live": live, "readings": readings,
           "budgets": {"live_cap": LIVE_CAP, "live_used": sum(1 for r in live.values() if r["status"] is not None),
                       "claude_cap": CLAUDE_CAP, "claude_used": claude_used},
           "decisions": decisions, "proposal": f"out/proposals/{run_id}.json", "fingerprint": p["fingerprint"]}
    policy.write_bytes(out / "run.json", (json.dumps(rec, indent=1, ensure_ascii=False) + "\n").encode("utf-8"))
    print(f"run {run_id}: loop {loop.exit}; evaluated {p['counts']['evaluated']}, skip rate {p['counts']['skip_rate']}; "
          f"shortlist {p['counts']['shortlist']}; defer {p['counts']['defer']}; escalate {p['counts']['escalate']}; "
          f"refuse {p['counts']['refuse']}; live checks {rec['budgets']['live_used']}; Claude {claude_used}")
    print(f"proposal: out/proposals/{run_id}.json  fingerprint {p['fingerprint']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
