"""Open every link in packet/*.md and confirm the target says what the link claims.
A link counts only if it is in packet/links.json with a phrase the target file must contain.
Checks contents, not just names. Exit 1 on any failure."""
import json, re, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
manifest_path = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "packet" / "links.json"
manifest = json.loads(manifest_path.read_text("utf-8"))["links"]
known = {(m["doc"], m["target"]) for m in manifest}
bad = 0
for doc in sorted((ROOT / "packet").glob("[0-9]*.md")):
    rel = f"packet/{doc.name}"
    for target in re.findall(r"\]\(\.\./([^)]+)\)", doc.read_text("utf-8")):
        if (rel, target) not in known:
            print(f"FAIL  {rel} -> {target}: link not in the manifest (unchecked claim)"); bad += 1
for m in manifest:
    path = ROOT / m["target"]
    if not path.is_file():
        print(f"FAIL  {m['doc']} -> {m['target']}: target missing"); bad += 1; continue
    ok = m["must_contain"] in path.read_text("utf-8", errors="replace")
    print(f"{'OK  ' if ok else 'FAIL'}  {m['doc']} -> {m['target']}: contains \"{m['must_contain']}\" = {ok}")
    bad += 0 if ok else 1
print(f"\n{len(manifest)} links checked, {bad} failures")
sys.exit(1 if bad else 0)
