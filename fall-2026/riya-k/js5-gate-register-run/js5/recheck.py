"""APPROVAL.md §3 rule 8: re-check the reviewed items before the write. Live (public GET) or from saved bodies.

A posting is 'listed' if its id is in its board's list now; its content_sha256 is recomputed from the new body with
the same parser the proposal used. This is the gate's own re-check. The INDEPENDENT check is tools/rehash.py.
"""

import gzip
import json
from datetime import datetime, timezone
from pathlib import Path

from . import agent, boards, gate


def recheck(proposal, now, raw_dir=None, live_get=None, save_dir=None):
    if (raw_dir is None) == (live_get is None):
        raise ValueError("give exactly one of raw_dir (saved bodies) or live_get (live)")
    wanted = {}
    for it in proposal["items"]:
        system, board = it["board"].split(":")
        wanted.setdefault((system, board), []).append(it)
    out = {"proposal_fingerprint": gate.fingerprint(proposal), "checked_at": gate.iso(now),
           "mode": "live" if live_get else f"saved bodies: {raw_dir}", "items": {}, "sources": {}}
    for (system, board), its in sorted(wanted.items()):
        if live_get:
            body, url = boards.fetch_live(system, board, save_dir, live_get)
            if save_dir:
                p = Path(save_dir) / f"{system}-{board}.json.gz"
                p.parent.mkdir(parents=True, exist_ok=True)
                p.write_bytes(gzip.compress(body))
            out["sources"][f"{system}:{board}"] = url
        else:
            body = boards.read_saved(raw_dir, system, board)
            out["sources"][f"{system}:{board}"] = str(raw_dir)
        now_by_id = {p["id"]: p for p in boards.parse(system, board, body)}
        for it in its:
            p = now_by_id.get(str(it["id"]))
            out["items"][gate.item_key(it)] = (
                {"status": "listed", "content_sha256": agent.content_sha256(p)} if p
                else {"status": "not listed", "content_sha256": None})
    return out


def utcnow():
    return datetime.now(timezone.utc).replace(microsecond=0)


def save(obj, path):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text(json.dumps(obj, indent=1, ensure_ascii=False) + "\n")
