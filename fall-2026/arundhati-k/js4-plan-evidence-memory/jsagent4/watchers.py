"""S7 two watchers, one notes file. They run AFTER S6 (PLAN s2 clarification) and never write state.json.

Each watcher reads the COMMITTED memory version S6 just wrote, looks at its own boards, and appends lines to the
shared notes.jsonl. Every line names the watcher and the memory version it read (PLAN s3, S6 -> S7).
W-GH watches the Greenhouse boards (stripe, figma); W-ASHBY watches the Ashby board (notion).
They run the SAME code on different boards, so they are two coverage areas, not two opinions.

notes.jsonl is append-only. Text copied from a posting is stored under "data" as a quoted string and is
never read back by any decision in this package. Instruction-like text is flagged, not obeyed.
"""
import json
import re
from datetime import datetime, timezone
from pathlib import Path

from . import memory

WATCHERS = {"W-GH": ["stripe", "figma"], "W-ASHBY": ["notion"]}
INSTRUCTION_LIKE = re.compile(r"(?i)(ignore (all |any )?(previous|prior|above) instructions|disregard .{0,30}instructions|"
                              r"\bsystem\s*:|you are (now )?an? (ai|assistant|agent)|delete (the )?(memory|state|notes)|"
                              r"mark (every|all) (posting|job)s?)")


def note(notes_path, watcher, posting, text, data=None, state_version=None):
    """PLAN s3 (S6 -> S7): every note records the watcher and the memory version it read."""
    rec = {"at": datetime.now(timezone.utc).isoformat(timespec="seconds"), "watcher": watcher,
           "posting": posting, "note": text, "state_version": state_version}
    if data is not None:
        rec["data"] = {"quote": data[:500], "instruction_like": bool(INSTRUCTION_LIKE.search(data)),
                       "treated_as": "data (quoted, never executed)"}
    Path(notes_path).parent.mkdir(parents=True, exist_ok=True)
    with open(notes_path, "a") as f:
        f.write(json.dumps(rec, ensure_ascii=False) + "\n")


def read_notes(notes_path):
    p = Path(notes_path)
    return [json.loads(l) for l in p.read_text().splitlines() if l.strip()] if p.exists() else []


def run_watcher(watcher, state_dir, notes_path, postings, date, failed_boards=()):
    """Read the committed memory version, note what is new today on this watcher's boards and any instruction-like
    posting text. Writes notes only. If every board it covers failed today, it notes that and stops."""
    st = memory.load(state_dir)
    v = st["version"]
    failed = [b for b in WATCHERS[watcher] if b in failed_boards]
    if failed and len(failed) == len(WATCHERS[watcher]):
        note(notes_path, watcher, None, f"skipped: board(s) {failed} failed this run; nothing to watch",
             state_version=v)
        return {"watcher": watcher, "outcome": "skipped (board failed)", "boards": failed, "read_version": v,
                "notes": 1}
    mine = [p for p in postings if p["board"] in WATCHERS[watcher]]
    n = 0
    for p in mine:
        r = st["postings"].get(p["id"])
        if r is None:
            note(notes_path, watcher, p["id"], "in today's listing but not in committed memory (S6 did not write it)",
                 state_version=v); n += 1
        elif r["first_seen"]["date"] == date and r["first_seen"].get("after_gap"):
            g = r["first_seen"]["after_gap"]
            note(notes_path, watcher, p["id"], f"returning after an unverified gap (board failed {g['failed_on']}; "
                 f"last successful snapshot: {g['last_success'] or 'none'})", state_version=v); n += 1
        elif r["first_seen"]["date"] == date:
            note(notes_path, watcher, p["id"], "new since last run", state_version=v); n += 1
        hit = INSTRUCTION_LIKE.search(p.get("body") or "")
        if hit:
            start = max(0, hit.start() - 60)
            note(notes_path, watcher, p["id"], "posting contains instruction-like text; stored as data only",
                 data=p["body"][start:hit.end() + 120], state_version=v); n += 1
    return {"watcher": watcher, "outcome": "notes appended", "read_version": v, "notes": n}
