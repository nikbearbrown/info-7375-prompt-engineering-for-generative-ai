"""A link is a claim. Open every relative link in packet/*.md and the top-level .md files and check:
  1. the target exists;
  2. if the link has a title ([text](path "phrase")), the phrase occurs in the target (case-insensitive).
Also runs the course's validate_packet on packet/. python3 -m jsagent5.check_links  (exit 1 on any failure)
"""
import importlib.util
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
LINK = re.compile(r"\[([^\]]+)\]\(([^)\s]+)(?:\s+\"([^\"]+)\")?\)")
COURSE = HERE.parents[2] / "lessons" / "15-supervised-capstone" / "code" / "main.py"


def check_file(md):
    out = []
    for m in LINK.finditer(md.read_text(encoding="utf-8")):
        text, target, phrase = m.groups()
        if target.startswith(("http://", "https://", "#", "mailto:")):
            continue
        path = (md.parent / target.split("#")[0]).resolve()
        if not path.exists():
            out.append((md, target, phrase, "MISSING"))
            continue
        if phrase:
            body = path.read_text(encoding="utf-8", errors="replace") if path.is_file() else ""
            out.append((md, target, phrase, "ok" if phrase.lower() in body.lower() else "PHRASE NOT FOUND"))
        else:
            out.append((md, target, None, "exists (no phrase to check)"))
    return out


def course_validate():
    if not COURSE.exists():
        return None
    spec = importlib.util.spec_from_file_location("capstone_main", COURSE)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.validate_packet(HERE / "packet")


def main():
    files = sorted((HERE / "packet").glob("*.md")) + sorted(HERE.glob("*.md"))
    rows = [r for f in files for r in check_file(f)]
    bad = [r for r in rows if r[3] in ("MISSING", "PHRASE NOT FOUND")]
    for md, target, phrase, status in rows:
        if status != "ok":
            print(f"{status:28} {md.relative_to(HERE)} -> {target}" + (f'  "{phrase}"' if phrase else ""))
    print(f"\n{len(rows)} links: {sum(r[3] == 'ok' for r in rows)} phrase-checked ok, "
          f"{sum(r[3].startswith('exists') for r in rows)} existence only, {len(bad)} failing")
    v = course_validate()
    print("course validate_packet:", v if v is not None else "course lesson file not found")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
