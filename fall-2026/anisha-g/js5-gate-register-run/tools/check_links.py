"""'A link is a claim': open every link in the packet and confirm the target says what the link says.
Each link is written as  [label](path) ... says: "phrase"  (several 'and "phrase"' allowed). Checks that the target exists
and contains every phrase. Usage: python3 tools/check_links.py   ->  out/packet_links.md; exit 1 if any link fails."""
import re, sys
from pathlib import Path
sys.path.insert(0, ".")
from js5 import io
rows, bad = [], 0
for doc in sorted(Path("packet").glob("*.md")):
    for line in doc.read_text().splitlines():
        for m in re.finditer(r"\[([^\]]+)\]\(([^)]+)\)([^\[]*)", line):
            label, target, rest = m.groups()
            if target.startswith("http"): continue
            phrases = re.findall(r'"((?:[^"\\]|\\.)+)"', rest.split("says:", 1)[1]) if "says:" in rest else []
            phrases = [p.replace('\\"', '"') for p in phrases]
            t = (doc.parent / target).resolve()
            if not t.exists(): ok, why = False, "target does not exist"
            elif not phrases: ok, why = False, "the link names no phrase to confirm"
            else:
                text = t.read_text(errors="replace"); miss = [p for p in phrases if p not in text]
                ok, why = (not miss), ("says it" if not miss else f"phrase not found: {miss}")
            bad += not ok
            rows.append(f"| {doc.name} | [{label}]({target}) | {'; '.join(phrases) or '—'} | {'OK' if ok else '**FAIL**'}: {why} |")
out = ["# Packet link check", "", f"{len(rows)} links, {bad} failing.", "", "| Document | Link | Phrase the target must contain | Result |", "|---|---|---|---|", *rows]
io.write("out/packet_links.md", "\n".join(out) + "\n")
print("\n".join(r for r in rows if "FAIL" in r) or "no failing links"); print(f"{len(rows)} links, {bad} failing")
sys.exit(1 if bad else 0)
