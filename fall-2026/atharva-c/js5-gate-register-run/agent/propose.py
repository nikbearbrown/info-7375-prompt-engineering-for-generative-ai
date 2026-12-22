"""Build a proposal from one finished run (APPROVAL.md sections 1, 4, 6).

    python3 -m agent.propose out/<run>            # writes out/<run>/proposal.json, prints the batches

Items are rebuilt from the run's raw board responses (out/<run>/raw/), not from
summary.md or claims.json: title, location and URL from the raw posting, pay
and sponsorship by the v1.3 extractors applied to the raw text, liveness from
out/<run>/liveness.jsonl, and a hash of the full raw text. The shortlist (which
uids) is the run's worker-A shortlist, read from claims.json.
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

from agent import fingerprint as FP
from agent import screen as S
from agent.claims import extract_pay_tiers, extract_sponsorship
from agent.filter import RULES_VERSION, judge
from agent.postings import load_run

GATE_VERSION = "v1.0"
BUDGET = 8                 # items per review (APPROVAL.md section 6)
EXPIRY_HOURS = 24          # after capture (APPROVAL.md section 1)
ISO = "%Y-%m-%dT%H:%M:%SZ"


def now_iso() -> str:
    return datetime.now(timezone.utc).strftime(ISO)


def parse(ts: str) -> datetime:
    return datetime.strptime(ts, ISO).replace(tzinfo=timezone.utc)


def make_item(p: dict, live: str) -> dict:
    tiers = [{"min": t["min"], "max": t["max"], "label": t["label"]} for t in extract_pay_tiers(p["text"])]
    return {"uid": p["uid"], "title": p["title"], "location": p["location"], "url": p["url"],
            "pay": {"tiers": tiers} if tiers else None,
            "sponsorship": extract_sponsorship(p["text"])["value"], "live": live,
            "text_sha256": FP.sha(p["text"])}


def assemble(scope, created_at, expires_at, items, held, budget=BUDGET, evaluated=None):
    """Cut ranked items into batches of <= budget, each with its own fingerprint."""
    batches = []
    for n, start in enumerate(range(0, len(items), budget), 1):
        chunk = items[start:start + budget]
        fp, hashes = FP.batch(scope, expires_at, chunk)
        batches.append({"n": n, "uids": [i["uid"] for i in chunk], "fingerprint": fp, "item_hashes": hashes,
                        "status": "awaiting review" if n == 1 else
                        f"DEFERRED: past attention budget ({budget} items per review); review after batch {n - 1}"})
    out = {"version": f"gate {GATE_VERSION}", "scope": scope, "created_at": created_at, "expires_at": expires_at,
           "budget": budget, "items": items, "batches": batches, "held": held}
    if evaluated is not None:
        in_b = len(items)
        out["skip"] = {"evaluated": evaluated, "in_batches": in_b, "held": len(held),
                       "skipped": evaluated - in_b, "skip_rate": round(1 - in_b / evaluated, 4) if evaluated else None}
    return out


def run_inputs(run_dir: Path):
    """(postings by uid, shortlist uids, liveness by uid, report, verify status) for one run folder."""
    run_dir = Path(run_dir)
    postings = {p["uid"]: p for p in load_run(run_dir)}
    claims = json.loads((run_dir / "claims.json").read_text())
    short = sorted({c["uid"] for c in claims if c.get("kind") == "listed"})
    live = {}
    lf = run_dir / "liveness.jsonl"
    if lf.exists():
        for line in lf.read_text().splitlines():
            r = json.loads(line)
            if "uid" in r:
                live[r["uid"]] = r["result"]
    report = json.loads((run_dir / "report.json").read_text())
    vs = json.loads((run_dir / "verify.json").read_text())["status"]
    return postings, short, live, report, vs


def scope_of(run_dir: Path, report: dict, boards_file: Path) -> dict:
    boards = json.loads(boards_file.read_text())["boards"]
    return {"run_id": report["run_id"], "boards": sorted(b["name"] for b in boards),
            "board_urls": {b["name"]: b["url"] for b in boards}, "captured_at": report["captured_at"],
            "mode": report.get("mode"), "seeded": bool(report.get("seeded")),
            "rules": {"filter": RULES_VERSION, "claims": "v1.3", "gate": GATE_VERSION}}


def rebuild_items(run_dir: Path, uids, live=None):
    """{uid: (item, text)} straight from the raw files. The gate calls this itself."""
    postings, _, lv, _, _ = run_inputs(run_dir)
    live = lv if live is None else live
    return {u: (make_item(postings[u], live.get(u, "not checked")), postings[u]["text"])
            for u in uids if u in postings}


def build(run_dir: Path, persona: dict, skills, boards_file: Path, created_at: str | None = None,
          budget: int = BUDGET) -> dict:
    run_dir = Path(run_dir)
    postings, short, live, report, _ = run_inputs(run_dir)
    scope = scope_of(run_dir, report, boards_file)
    created_at = created_at or now_iso()
    expires_at = (parse(report["captured_at"]) + timedelta(hours=EXPIRY_HOURS)).strftime(ISO)
    ranked = sorted(short, key=lambda u: (-(judge(postings[u], skills)["score"] or -9), u))
    items, held = [], []
    for u in ranked:
        p, lv = postings[u], live.get(u, "not checked")
        if lv == "gone":
            held.append({"uid": u, "title": p["title"], "decision": "REFUSED",
                         "reason": "its own API page returned 404 in this run", "quote": None})
            continue
        s = S.screen(p["text"], persona)
        if s:
            held.append({"uid": u, "title": p["title"], **s})
            continue
        items.append(make_item(p, lv))
    return assemble(scope, created_at, expires_at, items, held, budget, evaluated=len(postings))


def PR_now() -> str:
    return now_iso()


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="python3 -m agent.propose")
    ap.add_argument("run")
    ap.add_argument("--persona", default="examples/persona.example.json")
    ap.add_argument("--created-at", help="override the creation time (seeded demos only)")
    ap.add_argument("--out", help="where to write (default out/<run>/proposal.json)")
    a = ap.parse_args(argv)
    if (Path.cwd() / "PAUSE").exists():
        raise SystemExit("refusing: PAUSE file present")
    persona = json.loads(Path(a.persona).read_text())
    p = build(Path(a.run), persona, persona["skills"], Path("boards.json"), a.created_at)
    if a.created_at:      # reviewer finding 3: an overridden creation time is a simulation and says so
        p["label"] = (f"SIMULATED creation time: built at {PR_now()} with --created-at {a.created_at}; "
                      "fingerprints computed at build time")
    dest = Path(a.out or Path(a.run) / "proposal.json")
    from agent.policy import Policy, guarded_write
    guarded_write(Policy(Path.cwd()), dest, json.dumps(p, indent=2, ensure_ascii=False) + "\n")
    sk = p["skip"]
    print(f"{p['scope']['run_id']}: evaluated {sk['evaluated']}, in batches {sk['in_batches']}, held {sk['held']}, "
          f"skip rate {sk['skip_rate']:.1%}; expires {p['expires_at']}  -> {dest}")
    for b in p["batches"]:
        print(f"  batch {b['n']} [{b['fingerprint'][:12]}] {len(b['uids'])} items — {b['status']}")
        for u in b["uids"]:
            it = next(i for i in p["items"] if i["uid"] == u)
            print(f"      {u}  {it['title']}  ({it['location']}; live: {it['live']})")
    for h in p["held"]:
        print(f"  HELD {h['decision']}: {h['uid']} {h['title']} — {h['reason'][:90]}"
              + (f"\n        quote: \"{h['quote'][:120]}\"" if h.get("quote") else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main())
