"""Recheck (APPROVAL.md P9): a fresh GET of each batch item's own API page, at decision time.

    python3 -m agent.recheck out/<run> --batch 1      # <= 8 GETs, 0.5 s apart; writes out/<run>/recheck-<UTC>.jsonl

This is a different request from the board list the proposal was built on, made
later. It records whether the posting is still there (200 + same id = live,
404 = gone, anything else = unknown) and hashes the posting text as it reads
*now*, normalised by the same parser as the board list (agent/postings.py), so
an edit since the proposal shows up as a different hash.
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

from agent import fingerprint as FP
from agent import liveness as L
from agent.loop import live_fetch
from agent.policy import Policy, guarded_write
from agent.postings import _greenhouse, _lever, load_run

PAUSE_S = 0.5


def parse_single(ats: str, board: str, body: str) -> dict | None:
    try:
        data = json.loads(body or "")
    except ValueError:
        return None
    rows = _greenhouse(board, {"jobs": [data]}) if ats == "greenhouse" else _lever(board, [data])
    return rows[0] if rows else None


def recheck(targets: list[dict], fetch, policy, sleep=time.sleep, timeout: float = 5) -> list[dict]:
    """targets: postings (uid, ats, board, id). One GET each, no retry."""
    rows = []
    for n, t in enumerate(targets):
        url = L.posting_url(t["ats"], t["board"], t["id"])
        policy.check_request("GET", url)
        at = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        try:
            r = fetch(url, timeout)
            status, body = r.status, r.body
        except (TimeoutError, OSError):
            status, body = None, None
        result, why = L.classify(t["id"], status, body)
        row = {"uid": t["uid"], "url": url, "http": status, "result": result, "why": why, "at": at,
               "text_sha256_now": None, "title_now": None, "location_now": None}
        if result == "live":
            p = parse_single(t["ats"], t["board"], body)
            if p:
                row.update(text_sha256_now=FP.sha(p["text"]), title_now=p["title"], location_now=p["location"])
        rows.append(row)
        if n + 1 < len(targets):
            sleep(PAUSE_S)
    return rows


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="python3 -m agent.recheck")
    ap.add_argument("run")
    ap.add_argument("--batch", type=int, default=1)
    ap.add_argument("--proposal")
    a = ap.parse_args(argv)
    if (Path.cwd() / "PAUSE").exists():
        raise SystemExit("refusing: PAUSE file present (no network while paused)")
    run = Path(a.run)
    prop = json.loads(Path(a.proposal or run / "proposal.json").read_text())
    uids = prop["batches"][a.batch - 1]["uids"]
    if len(uids) > 8:
        raise SystemExit("refusing: more than 8 items in one recheck")
    by = {p["uid"]: p for p in load_run(run)}
    pol = Policy(Path.cwd())
    rows = recheck([by[u] for u in uids if u in by], live_fetch, pol)
    st = datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%SZ")
    dest = run / f"recheck-{st}.jsonl"
    guarded_write(pol, dest, "".join(json.dumps(r) + "\n" for r in rows))
    items = {i["uid"]: i for i in prop["items"]}
    for r in rows:
        same = r["text_sha256_now"] == items[r["uid"]]["text_sha256"] if r["result"] == "live" else None
        print(f"  {r['uid']}: {r['result']} (HTTP {r['http']}){'' if same is None else ', text unchanged' if same else ', TEXT CHANGED'}")
    print(f"  -> {dest}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
