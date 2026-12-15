"""Prints, for each saved judge reply, only the field name of each RESUME_FIELD
line and which kind of value it holds (one résumé entry, the whole list as
CANDIDATE shows it, several entries, or something else), plus the number of
POSTING_FIELD lines. Never reply text, posting text, a résumé value or a
verdict. Written by Claude.ai on 2026-12-15, after the shape check showed
every reply in the right line order. Run from the final-project folder."""
import json
from pathlib import Path

folder = Path("eval/judge_replies")
persona = json.loads(Path("resume_persona.json").read_text(encoding="utf-8"))


def kind_of(field, value):
    entries = persona.get(field)
    if isinstance(entries, int) and not isinstance(entries, bool):
        return "one entry" if value == str(entries) else "other"
    if not isinstance(entries, list):
        return "unknown field"
    if value in entries:
        return "one entry"
    if value == " | ".join(entries):
        return "whole list"
    pieces = [p.strip() for p in value.replace(",", "|").split("|")]
    if len(pieces) > 1 and all(p in entries for p in pieces):
        return "several entries"
    return "other"


for js in sorted(folder.glob("position_??.json")):
    rec = json.loads(js.read_text(encoding="utf-8"))
    raw = (folder / rec["file"]).read_bytes().decode("utf-8", "replace")
    kinds, posting_lines = [], 0
    for line in raw.split("\n"):
        if line.startswith("RESUME_FIELD: "):
            field, _, value = line[len("RESUME_FIELD: "):].partition("=")
            kinds.append(f"{field}: {kind_of(field, value)}")
        elif line.startswith("POSTING_FIELD: "):
            posting_lines += 1
    print(f"{rec['position']:02d} {rec['checker']} ({len(rec.get('problems', []))} problems): "
          + "; ".join(kinds) + f"; POSTING_FIELD lines {posting_lines}")