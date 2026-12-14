"""The ten-document packet (Chapter 15): structure, and the links between documents.

    python3 -m js5.packet check            # validate packet/ and every link in it
    python3 -m js5.packet check --strict   # also fail on links to sibling assignment folders that are absent
                                           # (they are present in the course repo, absent in the Canvas zip)

validate_packet() is my own, from the chapter's three conditions (containment, presence, a 40-character floor);
it says nothing about substance. check_links() treats a link as a claim: every relative link in the packet must
carry a title of the form  "says: <phrase>"  and the target must exist, any #anchor must be a heading of the
target, and the phrase must occur in the target. It cannot tell whether the phrase is the right thing to cite.
"""
import os
import re
import sys
import unicodedata
from pathlib import Path

from . import store

ARTIFACTS = ("brief", "data-boundary", "action-surface-map", "plan", "gates", "pre-mortem", "evidence",
             "artifact", "audit-note", "transfer-reflection")
MIN_CHARS = 40
HUMAN = "Evidence, authority, and understanding must still be assessed"
LINK = re.compile(r"(?<!!)\[([^\]]+)\]\(([^)\s]+)(?:\s+\"([^\"]*)\")?\)")


def validate_packet(folder):
    root = os.path.realpath(folder)
    issues = []
    for name in ARTIFACTS:
        p = os.path.realpath(os.path.join(root, name + ".md"))
        if os.path.commonpath([p, root]) != root:
            issues.append(f"{name}: outside packet")
        elif not os.path.isfile(p):
            issues.append(f"{name}: missing")
        elif len(Path(p).read_text(encoding="utf-8").strip()) < MIN_CHARS:
            issues.append(f"{name}: insufficient content")
    return {"structurally_complete": not issues, "issues": issues, "human_review": HUMAN}


def slug(heading):
    """GitHub's anchor for a heading."""
    h = unicodedata.normalize("NFKC", heading).strip().lower()
    h = re.sub(r"[^\w\- ]", "", h)
    return h.replace(" ", "-")


def _plain(s):
    s = re.sub(r"[*_`]", "", s)
    s = s.replace("\\|", "|")
    return re.sub(r"\s+", " ", s).strip().lower()


def check_links(folder, strict=False, base=store.BASE):
    folder = os.path.realpath(folder)
    out = {"checked": 0, "ok": 0, "problems": [], "outside_absent": [], "links": []}
    for name in sorted(os.listdir(folder)):
        if not name.endswith(".md"):
            continue
        src = os.path.join(folder, name)
        text = Path(src).read_text(encoding="utf-8")
        for label, target, title in LINK.findall(text):
            if re.match(r"^[a-z]+:", target):  # http(s):, mailto: — not a file claim
                continue
            out["checked"] += 1
            path, _, anchor = target.partition("#")
            full = os.path.realpath(os.path.join(folder, path)) if path else src
            row = {"from": name, "target": target, "says": None}
            out["links"].append(row)
            if not title or not title.startswith("says: "):
                out["problems"].append(f"{name}: [{label}]({target}) has no \"says: …\" title")
                continue
            phrase = title[len("says: "):]
            row["says"] = phrase
            if not os.path.exists(full):
                inside = os.path.commonpath([full, os.path.realpath(base)]) == os.path.realpath(base)
                if inside or strict:
                    out["problems"].append(f"{name}: {target}: target does not exist")
                else:
                    out["outside_absent"].append(f"{name}: {target}")
                continue
            if os.path.isdir(full):
                body = "\n".join(Path(os.path.join(full, f)).read_text(encoding="utf-8", errors="replace")
                                 for f in sorted(os.listdir(full)) if f.endswith((".md", ".json", ".txt", ".py")))
            else:
                body = Path(full).read_text(encoding="utf-8", errors="replace")
            if anchor:
                heads = [slug(h) for h in re.findall(r"^#+\s+(.+?)\s*$", body, re.M)]
                if anchor not in heads:
                    out["problems"].append(f"{name}: {target}: no heading with anchor #{anchor}")
                    continue
            if _plain(phrase) not in _plain(body):
                out["problems"].append(f"{name}: {target}: does not say {phrase!r}")
                continue
            out["ok"] += 1
    return out


def main(argv=None):
    argv = argv if argv is not None else sys.argv[1:]
    folder = os.path.join(store.BASE, "packet")
    v = validate_packet(folder)
    links = check_links(folder, strict="--strict" in argv)
    print(f"structure: {'complete' if v['structurally_complete'] else 'INCOMPLETE'} {v['issues'] or ''}")
    print(f"           {v['human_review']}")
    print(f"links: {links['checked']} checked, {links['ok']} say what their title claims, "
          f"{len(links['problems'])} problems, {len(links['outside_absent'])} point outside this folder and are absent here")
    for p in links["problems"]:
        print("  PROBLEM", p)
    for p in links["outside_absent"]:
        print("  absent here (present in the course repo):", p)
    return 0 if v["structurally_complete"] and not links["problems"] else 2


if __name__ == "__main__":
    sys.exit(main())
