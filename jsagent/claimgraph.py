"""JS5 Step 3: the claim-to-evidence graph and the link checker.

Claims. Every factual sentence in the final report ends with a marker like [C3]. Each marker must have a registry entry naming the
record that supports it and a check that recomputes the claim from that record: supported, contradicted, or (no entry) unsupported.
A sentence with a number or a universal word (every, all, none, never, always, only, each) but no marker is an unmarked claim, which
is also unsupported. The report is "clean" only when every claim is supported and nothing is unmarked.

Links. In the packet, a link is a claim: [text](target) <!-- says: "phrase" -->. The checker opens the target and confirms the
phrase is in it. Links into the course repository resolve to the local clone of it, so no network is used.
"""
import re
from pathlib import Path

from . import filter as flt

MARK = re.compile(r"\[(C\d+)\]")
CLAIMISH = re.compile(r"\d|\b(every|all|none|never|always|only|each)\b", re.I)
LINK = re.compile(r"\[([^\]]+)\]\(([^)\s]+)\)(\s*<!--\s*says:\s*\"([^\"]+)\"\s*-->)?")
BYLINE = re.compile(r"^Ethan Gomes \u00b7 INFO 7375( \u00b7 [^.!?]*)?$")   # the document byline: metadata, not a claim
COURSE = re.compile(r"^https://github\.com/nikbearbrown/info-7375-prompt-engineering-for-generative-ai/(?:blob|tree)/main/(.+)$")


def _prose(text):
    fence = False
    for line in text.splitlines():
        s = line.strip()
        if s.startswith("```"):
            fence = not fence
            continue
        if fence or not s or s.startswith(("#", "|", "<!--")) or BYLINE.match(s):
            continue
        yield s


def parse_report(text):
    claims, unmarked = [], []
    for line in _prose(text):
        line = re.sub(r"([.!?])\s*((?:\[C\d+\]\s*)+)", lambda m: " " + m.group(2).strip() + m.group(1) + " ", line)  # keep a marker with its sentence
        for sent in flt.sentences(line):
            ids = MARK.findall(sent)
            if ids:
                for i in ids:
                    claims.append({"id": i, "text": MARK.sub("", sent).strip()})
            elif CLAIMISH.search(sent):
                unmarked.append(sent)
    return claims, unmarked


def graph(text, registry):
    claims, unmarked = parse_report(text)
    nodes = []
    for c in claims:
        entry = registry.get(c["id"])
        if entry is None:
            nodes.append(dict(c, status="unsupported", record=None, value=None))
            continue
        value, ok = entry["check"]()
        nodes.append(dict(c, status="supported" if ok else "contradicted", record=entry["record"], value=value))
    clean = all(n["status"] == "supported" for n in nodes) and not unmarked
    return {"claims": nodes, "unmarked": unmarked, "clean": clean}


def _norm(s):
    return re.sub(r"\s+", " ", s).strip().lower()


def check_links(md, base, course_root):
    out = []
    for m in LINK.finditer(md):
        text, target, says = m.group(1), m.group(2), m.group(4)
        course = COURSE.match(target)
        if course:
            path = Path(course_root) / course.group(1)
        elif target.startswith(("http://", "https://")):
            out.append({"text": text, "target": target, "says": says, "status": "external, not checked"})
            continue
        else:
            path = Path(base) / target.split("#", 1)[0]
        if not says:
            status = "no claim given"
        elif not path.exists():
            status = "missing"
        else:
            f = path / "README.md" if path.is_dir() else path
            body = f.read_text(errors="replace") if f.exists() else ""
            body = re.sub(r"<!--.*?-->", "", body, flags=re.S)   # the target's own hidden says-comments don't count
            status = "ok" if _norm(says) in _norm(body) else "does not say it"
        shown = f"<course repo>/{course.group(1)}" if course else target.split("#", 1)[0]   # never a local absolute path
        out.append({"text": text, "target": target, "resolved": shown, "says": says, "status": status})
    return out
