"""Choose the 40 evaluation postings, fetch dated evidence, and freeze the dev/held-out split.

Run once, before any rule was tuned (2026-12-20). The selection is mechanical so it cannot be
steered toward easy cases:
  * 11 real postings carried from the 2026-10-21 live run (re-checked, not re-chosen; the
    fake job ID from that run is a deliberate failure case instead, eval/failure_cases.json);
  * 29 current postings: per board, titles matching the persona's keywords, US/MA locations,
    sorted by job id, first N per board.
The split is by SHA-256 of "optc-split-2026-12-20:" + uid: the 20 lowest hashes are held out.

    python3 scripts/collect.py            # network: about 42 public GETs
"""
from __future__ import annotations

import hashlib
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from optc import common, tools  # noqa: E402

CARRIED = [("pathai", "8696764002"), ("formlabs", "7506561"), ("coherehealth", "7742105003"),
           ("formlabs", "8262437"), ("klaviyo", "7727703003"), ("klaviyo", "7737707003"),
           ("everquote", "8008555003"), ("abacusinsights", "8881403002"), ("cargurus", "7972453"),
           ("formlabs", "7954978"), ("iterativehealth", "4687861006")]
PER_BOARD = {"pathai": 3, "formlabs": 3, "coherehealth": 3, "klaviyo": 4, "everquote": 2,
             "abacusinsights": 1, "cargurus": 4, "iterativehealth": 1, "toast": 3,
             "ginkgobioworks": 2, "recordedfuture": 3}
KW = re.compile(r"data|analyst|analytics|software engineer|business intelligence|machine learning", re.I)
US = re.compile(r"\bMA\b|massachusetts|boston|cambridge|somerville|united states|remote\s*-?\s*us|\bUSA?\b", re.I)
SALT = "optc-split-2026-12-20:"


def main() -> int:
    day = common.utcnow().date().isoformat()
    picked = [(b, j, "carried-2026-10-21") for b, j in CARRIED]
    seen = {f"{b}:{j}" for b, j, _ in picked}
    for board, n in PER_BOARD.items():
        jobs = sorted((j for j in tools.list_board(board)
                       if KW.search(j["title"] or "") and US.search(j["location"] or "")),
                      key=lambda j: int(j["job_id"]))
        for j in jobs:
            if n == 0:
                break
            if f"{board}:{j['job_id']}" in seen:
                continue
            picked.append((board, j["job_id"], f"listed-{day}"))
            seen.add(f"{board}:{j['job_id']}")
            n -= 1
    evidence, cands = {}, []
    for board, job_id, why in picked:
        ev = tools.fetch_posting(board, job_id)
        evidence[ev["uid"]] = ev
        cands.append({"uid": ev["uid"], "board": board, "job_id": job_id, "selected_because": why,
                      "title": ev.get("title"), "location": ev.get("location"),
                      "url": ev.get("absolute_url") or f"https://job-boards.greenhouse.io/{board}/jobs/{job_id}"})
        print(f"{ev['http_status']}  {ev['uid']:42} {str(ev.get('title'))[:50]}")
    order = sorted(cands, key=lambda c: hashlib.sha256((SALT + c["uid"]).encode()).hexdigest())
    held = {c["uid"] for c in order[:20]}
    for c in cands:
        c["split"] = "heldout" if c["uid"] in held else "dev"
    tools.write_text(common.OUT / "collect" / f"candidates-{day}.json", common.dumps({"collected": day, "candidates": cands}))
    tools.write_text(common.OUT / "collect" / f"evidence-{day}.json", common.dumps(evidence))
    print(f"{len(cands)} candidates, {len(held)} held out -> out/collect/ (copy to eval/ to freeze)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
