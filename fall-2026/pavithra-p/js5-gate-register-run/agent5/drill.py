"""P8: the injection point for the controlled failure (PLAN.md section 9). New code, outside the MANIFEST.

The JS4 watcher's --replay reads trace-<watcher>.jsonl files with S2 rows that name a raw list file. The Nov 25 run
(JS3) has no such files, so this writes them (REPLAY). In replay the watcher makes no lookups, so C1 falls back to
"in a board list" and says supported, even for a posting that has closed since.

  stamp "original": the S2 rows point at the Nov 25 raw files themselves. The proposal's expiry counts from Nov 25,
                    so it should be EXPIRED before any review (stage 1).
  stamp "now":      the same bytes are copied under drills/<id>/raw/ with the drill's own time stamp, TRIGGERED ON
                    PURPOSE, to look like a posting that closed after the fetch but inside the 48 hours (stage 2).
The drill's memory is a throwaway folder, memory/drill-<id>/, seeded by JS4's I0 from Day 0, so the live memory files
are not touched.
"""
import json
from datetime import datetime, timezone
from pathlib import Path

from agent import ats
from agent4 import common

from . import canon, paths

SOURCE_RUN = "20261125T204144Z"  # JS3 run, Day 0 (SEEDED in JS4); its raw files are in evidence/raw/


def make(drill_id, stamp="original", now=None, root=None):
    root = Path(root or paths.ROOT)
    now = now or datetime.now(timezone.utc)
    out = root / "drills" / drill_id
    replay = out / "replay"
    watchers = json.loads((root / "config" / "watchers.json").read_text(encoding="utf-8"))
    made = {"drill": drill_id, "stamp": stamp, "source_run": SOURCE_RUN, "made_at": paths.iso(now), "boards": {}}
    for name, boards in sorted(watchers.items()):
        rows = []
        for board in boards:
            system, board_name = board.split(":", 1)
            src = Path("evidence/raw") / f"{SOURCE_RUN}-{system}-{board_name}-a1.json"
            body = (root / src).read_bytes()
            try:
                jobs = ats.parse(system, body.decode("utf-8"))
            except Exception as e:  # no-such-board: its saved answer is not a list, so no row (an expected failure)
                made["boards"][board] = f"no S2 row: the saved answer is not a list ({type(e).__name__})"
                continue
            raw = src
            if stamp == "now":
                raw = Path("drills") / drill_id / "raw" / f"{now.strftime('%Y%m%dT%H%M%SZ')}-DRILL-{system}-{board_name}-a1.json"
                paths.write_bytes(root / raw, body, root)
            rows.append({"step": "S2", "board": board, "decision": "checked", "raw": str(raw),
                         "label": f"REPLAY of {src} ({'TRIGGERED ON PURPOSE: re-stamped' if stamp == 'now' else 'original stamp'})",
                         "sha256": canon.sha256_bytes(body)})
            made["boards"][board] = {"raw": str(raw), "postings": len(jobs), "sha256": canon.sha256_bytes(body)}
        paths.write_bytes(replay / f"trace-{name}.jsonl",
                          "".join(json.dumps(r, sort_keys=True) + "\n" for r in rows).encode("utf-8"), root)
    paths.write_bytes(out / "drill.json", json.dumps(made, indent=1, sort_keys=True).encode("utf-8"), root)
    return replay, made


def memory_dir(drill_id, root=None):
    """memory/drill-<id>/: inside memory/ so the JS4 write policy allows it, outside the live state.v<n>.json files."""
    return Path(root or paths.ROOT) / "memory" / f"drill-{drill_id}"


def live_memory_digest(root=None):
    """sha256 of every live memory version file, to show the drill did not touch them."""
    mem = Path(root or common.ROOT) / "memory"
    return {p.name: canon.sha256_bytes(p.read_bytes()) for p in sorted(mem.glob("state.v*.json"))}
