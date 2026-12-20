"""Prints only the shape of each saved judge reply (one letter per line)
and the kind of each checker problem: never reply text, posting text or a
verdict. Written by Claude.ai on 2026-12-15 to find why 17 of 17 first
replies failed the judge-v2 checker. Run from the final-project folder."""
import json
import re
from pathlib import Path

folder = Path("eval/judge_replies")
PREFIX = {"VERDICT: ": "V", "RESUME_FIELD: ": "R", "POSTING_FIELD: ": "P", "REASON: ": "E"}


def kind(line):
    for p, k in PREFIX.items():
        if line.startswith(p):
            return k
    return "_" if line.strip() == "" else "?"


def category(msg):
    rules = [("carriage return", r"reply contains a carriage return"),
             ("blank line", r"line \d+ is not a §6 line: ''$"),
             ("Markdown or fence line", r"line \d+ is not a §6 line: '(\*|`|#|-|>)"),
             ("other non-format line", r"line \d+ is not a §6 line: "),
             ("line order", r"lines are not exactly one VERDICT"),
             ("verdict word", r"line \d+: VERDICT "),
             ("field without =", r"line \d+: \w+ has no '='"),
             ("field without name", r"line \d+: \w+ has no field name"),
             ("field with empty value", r"line \d+: \w+ .* has an empty value"),
             ("RESUME_FIELD name not allowed", r"line \d+: RESUME_FIELD name "),
             ("POSTING_FIELD name not allowed", r"line \d+: POSTING_FIELD name "),
             ("empty REASON", r"line \d+: REASON is empty"),
             ("citations not checked", r"citations not checked: format failed"),
             ("RESUME_FIELD value not in resume", r"RESUME_FIELD \S+? is not a r"),
             ("POSTING_FIELD text not found", r"POSTING_FIELD ")]
    for name, pattern in rules:
        if re.match(pattern, msg):
            return name
    return "unrecognised"


totals = {}
for js in sorted(folder.glob("position_??.json")):
    rec = json.loads(js.read_text(encoding="utf-8"))
    raw = (folder / rec["file"]).read_bytes().decode("utf-8", "replace")
    text = raw[:-1] if raw.endswith("\n") else raw
    shape = "".join(kind(line) for line in text.split("\n"))
    cats = [category(m) for m in rec.get("problems", [])]
    for c in cats:
        totals[c] = totals.get(c, 0) + 1
    cr = " CR" if "\r" in raw else ""
    print(f"{rec['position']:02d} {rec['checker']}: shape {shape}{cr}; " + "; ".join(cats))
print("totals: " + "; ".join(f"{k} {v}" for k, v in sorted(totals.items())))