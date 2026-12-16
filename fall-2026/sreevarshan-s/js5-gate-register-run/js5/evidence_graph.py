"""Claim-to-evidence graph (Phase F): check every link, compute each claim's status, write the report.

    python3 -m js5.evidence_graph            check and write evidence/graph.json and EVIDENCE_GRAPH.md
    python3 -m js5.evidence_graph --check    check only; exit 1 on any problem

A claim is supported only if every evidence link resolves and every expected value matches.
Evidence of type upstream_record resolves but cannot be verified offline: the claim is inconclusive.
A claim with no evidence is unsupported. Unsupported claims are allowed only as a labelled
intentional example, and are removed from the final report. git_commit evidence is checked when
.git exists; elsewhere (the submission ZIP) it is reported as not checkable here.
"""
from __future__ import annotations

import ast
import json
import zlib
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
CLAIMS = "evidence/claims.json"
TYPES = {"observed_output", "upstream_record", "test", "text_contains", "heading", "path_absent",
         "no_json_in_dir", "git_commit"}
FIELDS = {"id", "claim", "expected_status", "evidence"}
EV_FIELDS = {"file", "type", "observed_at", "verification"}


def _pointer(obj, ptr: str):
    for part in [p for p in ptr.split("/") if p != ""]:
        obj = obj[int(part)] if isinstance(obj, list) else obj[part]
    return obj


def _git_object(git: Path, sha: str) -> tuple[str, bytes] | None:
    """Read a loose git object by (possibly abbreviated) id. None if it is not a loose object."""
    d = git / "objects" / sha[:2]
    hits = [f for f in d.iterdir() if f.name.startswith(sha[2:])] if d.is_dir() else []
    if len(hits) != 1:
        return None
    raw = zlib.decompress(hits[0].read_bytes())
    head, body = raw.split(b"\x00", 1)
    return head.split(b" ")[0].decode(), body


def _git_tree_paths(git: Path, tree_sha: str, prefix: str = "") -> set[str] | None:
    obj = _git_object(git, tree_sha)
    if obj is None or obj[0] != "tree":
        return None
    paths, body = set(), obj[1]
    while body:
        sp, nul = body.index(b" "), body.index(b"\x00")
        mode, name, sha = body[:sp].decode(), body[sp + 1:nul].decode(), body[nul + 1:nul + 21].hex()
        body = body[nul + 21:]
        if mode == "40000":
            sub = _git_tree_paths(git, sha, prefix + name + "/")
            if sub is None:
                return None
            paths |= sub
        else:
            paths.add(prefix + name)
    return paths


def git_commit_tree(root: Path, short: str) -> set[str] | None:
    """Paths in a commit's tree, read from loose objects with zlib (no git command). None if not readable."""
    git = Path(root) / ".git"
    if not git.is_dir():
        return None
    obj = _git_object(git, short)
    if obj is None or obj[0] != "commit":
        return None
    tree = obj[1].split(b"\n", 1)[0].split(b" ")[1].decode()
    return _git_tree_paths(git, tree)


def check_link(root: Path, ev: dict) -> tuple[str, str]:
    """Returns (state, detail). state: ok | unverifiable | broken."""
    missing = EV_FIELDS - set(ev)
    if missing:
        return "broken", f"evidence fields missing: {sorted(missing)}"
    t, path = ev["type"], root / ev["file"]
    if t not in TYPES:
        return "broken", f"unknown evidence type {t!r}"
    if t == "path_absent":
        return ("ok", "absent") if not path.exists() else ("broken", f"{ev['file']} exists")
    if t == "no_json_in_dir":
        found = sorted(p.name for p in path.glob("*.json")) if path.is_dir() else []
        return ("ok", "no JSON files") if not found else ("broken", f"found {found}")
    if t == "git_commit":
        paths = git_commit_tree(root, ev["record"])
        if paths is None:
            return "unverifiable", "commit not readable here (no .git, as in the submission ZIP, or packed objects)"
        want = ev.get("expect", {})
        bad = [f"{p} missing" for p in want.get("present", []) if p not in paths] + \
              [f"{p} present" for p in want.get("absent", []) if p in paths]
        return ("broken", f"commit {ev['record']}: {bad}") if bad else ("ok", f"commit {ev['record']} tree checked")
    if not path.is_file():
        return "broken", f"dangling link: {ev['file']} does not exist"
    if t == "test":
        tree = ast.parse(path.read_text(encoding="utf-8"))
        names = {n.name for n in ast.walk(tree) if isinstance(n, ast.FunctionDef)}
        return ("ok", "test function exists") if ev.get("record") in names else \
            ("broken", f"dangling link: no test {ev.get('record')!r} in {ev['file']}")
    text = path.read_text(encoding="utf-8")
    if t == "text_contains":
        return ("ok", "text found") if ev.get("record") and ev["record"] in text else ("broken", "text not found")
    if t == "heading":
        heads = {line.strip() for line in text.splitlines() if line.startswith("#")}
        return ("ok", "heading found") if ev.get("record") in heads else ("broken", "heading not found")
    try:
        value = _pointer(json.loads(text), ev.get("record", ""))
    except (KeyError, IndexError, ValueError, TypeError) as exc:
        return "broken", f"dangling link: {ev['file']}#{ev.get('record')} ({type(exc).__name__})"
    if "expect" in ev and value != ev["expect"]:
        return "broken", f"value {value!r} != expected {ev['expect']!r}"
    if t == "upstream_record":
        return "unverifiable", "upstream record resolves; it cannot be re-observed offline"
    return "ok", "value matches" if "expect" in ev else "resolves"


def build(root: Path = REPO) -> dict:
    data = json.loads((Path(root) / CLAIMS).read_text(encoding="utf-8"))
    problems, out, seen = [], [], set()
    for c in data["claims"]:
        missing = FIELDS - set(c)
        if missing:
            problems.append(f"{c.get('id')}: fields missing {sorted(missing)}")
            continue
        if c["id"] in seen:
            problems.append(f"{c['id']}: duplicate claim id")
        seen.add(c["id"])
        links = []
        for ev in c["evidence"]:
            state, detail = check_link(Path(root), ev)
            links.append({**ev, "state": state, "detail": detail})
        states = {lk["state"] for lk in links}
        if not links:
            status = "unsupported"
        elif "broken" in states:
            status = "unsupported"
            problems.extend(f"{c['id']}: {lk['detail']}" for lk in links if lk["state"] == "broken")
        elif any(lk["type"] == "upstream_record" for lk in links):
            status = "inconclusive"
        else:
            status = "supported"
        if status == "supported" and "unverifiable" in states:
            status = "inconclusive"   # a link could not be checked here
        if status == "unsupported" and not c.get("intentional_unsupported_example"):
            problems.append(f"{c['id']}: unsupported claim not labelled as an intentional example")
        git_absent = not (Path(root) / ".git").is_dir()
        excused = (c["expected_status"] == "supported" and status == "inconclusive" and git_absent
                   and all(lk["state"] == "ok" or lk["type"] == "git_commit" for lk in links))
        if status != c["expected_status"] and not excused:
            problems.append(f"{c['id']}: computed status {status} != expected {c['expected_status']}")
        out.append({"id": c["id"], "claim": c["claim"], "status": status, "expected_status": c["expected_status"],
                    "intentional_unsupported_example": bool(c.get("intentional_unsupported_example")),
                    "note": c.get("note"), "evidence": links,
                    "in_final_report": status != "unsupported"})
    return {"claims": out, "problems": problems,
            "counts": {s: sum(c["status"] == s for c in out) for s in ("supported", "inconclusive", "unsupported")}}


def render(g: dict) -> str:
    L = ["# Evidence graph", "",
         "Generated by `python3 -m js5.evidence_graph` from `evidence/claims.json`; machine-readable copy "
         "`evidence/graph.json`. Every link is opened and every expected value compared. Claude wrote the "
         "claims; no claim here says a human reviewed or approved anything.", "",
         f"Counts: {g['counts']}. Problems: {len(g['problems'])}.", "",
         "## Final report claims", "",
         "| id | claim | status | evidence (file · record · type · observed · verification) |", "|---|---|---|---|"]
    for c in g["claims"]:
        if not c["in_final_report"]:
            continue
        ev = "<br>".join(f"`{e['file']}` · `{e.get('record', '')}` · {e['type']} · {e['observed_at']} · "
                         f"{e['verification']} → **{e['state']}**" for e in c["evidence"])
        L.append(f"| {c['id']} | {c['claim']} | **{c['status']}** | {ev} |")
    L += ["", "## Removed from the final report", "",
          "Unsupported claims are not reported as findings. The one below is a deliberately unsupported example, "
          "kept here to show that the check removes it.", ""]
    for c in g["claims"]:
        if not c["in_final_report"]:
            L.append(f"- **{c['id']}** (unsupported{', intentional example' if c['intentional_unsupported_example'] else ''}): "
                     f"\"{c['claim']}\" — {c['note'] or 'no evidence'}")
    L += ["", "## Problems", ""] + ([f"- {p}" for p in g["problems"]] or ["None."]) + [""]
    return "\n".join(L)


def main(argv=None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    g = build()
    if args != ["--check"]:
        (REPO / "evidence/graph.json").write_text(json.dumps(g, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        (REPO / "EVIDENCE_GRAPH.md").write_text(render(g), encoding="utf-8")
    print(json.dumps({"counts": g["counts"], "problems": g["problems"]}, indent=2))
    return 1 if g["problems"] else 0


if __name__ == "__main__":
    sys.exit(main())
