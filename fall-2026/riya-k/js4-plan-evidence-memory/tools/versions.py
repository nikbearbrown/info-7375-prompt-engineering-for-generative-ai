"""List every memory and notes version (from disk, sha256-verified) with who wrote it, on what parent, for which day.

    python3 tools/versions.py > runs/VERSIONS.md
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from js4.vstore import VStore  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
for name in ("memory", "notes"):
    s = VStore(ROOT / "runs" / name, name)
    _, head, _, rep = s.read_head()
    print(f"## {name} (HEAD = v{head}{', repaired' if rep else ''})\n")
    print("| version | parent | written by | written at (UTC) | day label | sha256 | size |\n|---|---|---|---|---|---|---|")
    for n in s.versions():
        doc, sha = s.load_version(n)
        extra = (f"{len(doc.get('boards', {}))} boards, {sum(len(b['postings']) for b in doc.get('boards', {}).values())} postings"
                 if name == "memory" else f"{len(doc.get('notes', []))} notes")
        print(f"| v{n} | {doc['parent_version']} | {doc['written_by']} | {doc['written_at']} | {doc['day_label']} | "
              f"`{sha[:12]}` | {extra} |")
    print()
