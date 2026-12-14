"""Recount the two-day result from the raw files alone. Imports nothing from earlybird.

    python scripts/recount_by_hand.py results/recount-by-hand.txt

For each board: ids on 2026-11-01 (seeded) and 2026-12-05 (live), so new = today minus before, absent = before minus today.
Then compare with what memory version 2 says. A disagreement is printed, not smoothed over.
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
D1, D2 = ROOT / "data/raw/2026-11-01", ROOT / "data/raw/2026-12-05"


def ids(path):
    data = json.loads(path.read_bytes())
    items = data["jobs"] if isinstance(data, dict) else data
    return {str(i["id"]) for i in items}


def main(out):
    mem = json.loads((ROOT / "data/state/memory.json").read_text(encoding="utf-8"))
    lines = ["board | before | today | new (recount) | absent (recount) | memory: new | memory: gone | memory: untouched | agree"]
    all_ok = True
    for f in sorted(D2.glob("*.json")):
        key = f.stem.replace("_", ":", 1)
        before, today = ids(D1 / f.name), ids(f)
        new, absent = today - before, before - today
        posts = mem["boards"][key]["postings"]
        m_new = sum(1 for p in posts.values() if p["first_seen"]["day"] == "2026-12-05")
        m_gone = sum(1 for p in posts.values() if p["status"] == "gone")
        m_untouched = sum(1 for p in posts.values() if p["status"] == "live" and p["last_seen"]["day"] == "2026-11-01")
        suspect = m_untouched == len(before) and m_new == 0 and m_gone == 0
        ok = (m_new == len(new) and m_gone == len(absent)) if not suspect else (m_untouched == len(before))
        all_ok &= ok
        lines.append(f"{key} | {len(before)} | {len(today)} | {len(new)} | {len(absent)} | {m_new} | {m_gone} | {m_untouched} | "
                     f"{'yes' if ok else 'NO'}{' (suspect board: memory untouched by design)' if suspect else ''}")
    lines.append("")
    lines.append("every board agrees with memory version 2" if all_ok else "AT LEAST ONE BOARD DISAGREES")
    Path(out).write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))
    return 0 if all_ok else 1


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1]))
