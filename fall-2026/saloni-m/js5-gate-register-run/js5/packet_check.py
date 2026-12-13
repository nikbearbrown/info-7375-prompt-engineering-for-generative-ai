"""The Chapter 15 packet validator, written for this packet (new in JS5), plus a link check.

    python3 -m js5.packet_check            # structure: ten files, inside packet/, present, >= 40 chars
    python3 -m js5.packet_check --links    # every relative link in packet/*.md and the top-level *.md
                                           # resolves, and each entry in packet/links.json holds its phrase

Structure is not substance: a passing packet can still be ten islands or wrong. links.json turns
"this link says X" into a check that X is in the target, which still is not proof the target is right.
Lines that still ask for Saloni's own words (marked SALONI-WRITES) are reported as pending.
"""
import argparse
import json
import os
import re
import sys

from js5.common import HERE

ARTIFACTS = ("brief", "data-boundary", "action-surface-map", "plan", "gates", "pre-mortem", "evidence",
             "artifact", "audit-note", "transfer-reflection")
MIN_CHARS = 40
LINK = re.compile(r"\[[^\]]*\]\(([^)\s]+)\)")
PENDING = "SALONI-WRITES"


def validate_packet(folder):
    root = os.path.realpath(folder)
    issues, pending = [], []
    for name in ARTIFACTS:
        path = os.path.join(root, name + ".md")
        real = os.path.realpath(path)
        if os.path.commonpath([real, root]) != root:
            issues.append(f"{name}: outside packet")
            continue
        if not os.path.isfile(real):
            issues.append(f"{name}: missing")
            continue
        with open(real, encoding="utf-8") as f:
            body = f.read()
        if len(body.strip()) < MIN_CHARS:
            issues.append(f"{name}: insufficient content")
        if PENDING in body:
            pending.append(f"{name}: {body.count(PENDING)} part(s) waiting for Saloni")
    return {"structurally_complete": not issues, "issues": issues, "pending_human": pending}


def check_links(root=HERE):
    files = [os.path.join(root, "packet", f) for f in sorted(os.listdir(os.path.join(root, "packet"))) if f.endswith(".md")]
    files += [os.path.join(root, f) for f in sorted(os.listdir(root)) if f.endswith(".md")]
    broken = []
    n = 0
    for src in files:
        with open(src, encoding="utf-8") as f:
            text = f.read()
        for target in LINK.findall(text):
            if re.match(r"^[a-z]+://", target) or target.startswith("#") or target.startswith("mailto:"):
                continue
            n += 1
            path = os.path.normpath(os.path.join(os.path.dirname(src), target.split("#")[0]))
            if not os.path.exists(path):
                broken.append(f"{os.path.relpath(src, root)} -> {target}")
    claims = []
    spec = os.path.join(root, "packet", "links.json")
    if os.path.exists(spec):
        with open(spec, encoding="utf-8") as f:
            for c in json.load(f):
                tgt = os.path.normpath(os.path.join(root, "packet", c["target"]))
                ok = os.path.exists(tgt) and c["phrase"].lower() in open(tgt, encoding="utf-8").read().lower()
                claims.append({"from": c["from"], "target": c["target"], "claim": c["claim"], "phrase_found": ok})
    return {"relative_links": n, "broken": broken, "link_claims": len(claims),
            "link_claims_failed": [c for c in claims if not c["phrase_found"]]}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--links", action="store_true")
    a = ap.parse_args(argv)
    res = validate_packet(os.path.join(HERE, "packet"))
    for fn in sorted(os.listdir(HERE)):
        if fn.endswith(".md") and fn != "NOTES-FOR-SALONI.md":
            n = open(os.path.join(HERE, fn), encoding="utf-8").read().count(PENDING)
            if n:
                res["pending_human"].append(f"{fn}: {n} part(s) waiting for Saloni")
    if a.links:
        res["links"] = check_links()
    print(json.dumps(res, indent=1))
    bad = res["issues"] or (a.links and (res["links"]["broken"] or res["links"]["link_claims_failed"]))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
