#!/usr/bin/env python3
"""Check the claim-to-evidence graph (plan G11): every claim in the report points to the record that supports it.

Standard library only; it imports none of this project's modules (tests/test_claim_graph.py checks that).
    python3 claim_graph_check.py                       claims/claim-graph.json against the report documents below
    python3 claim_graph_check.py --graph G --report F [F ...] [--render OUT.md]

The graph is JSON: {"claims": [{"id": "C01", "claim": "...", "label": "LIVE|HISTORICAL|SYNTHETIC|RECORD",
"status": "supported|unsupported", "why": "...", "evidence": [ ... ]}]}. Each evidence item is one of:
  {"type": "file",        "path": P}                                       the file exists
  {"type": "json",        "path": P, "at": [k, ...], "equals"|"contains"|"length": V}
  {"type": "count",       "path": P, "at": [...], "where": {...}|V, "equals": N}   items (or dict values) matching
  {"type": "all-match",   "path": P, "at": [...], "field": [...], "regex": R}      every item's field matches R (at least one)
  {"type": "text",        "path": P, "contains": S}                        the text file contains S
  {"type": "fingerprint", "path": P, "equals": H}                          sha256 of the JSON's canonical form (APPROVAL.md §2)
  {"type": "git-order",   "before": A, "after": B}                         commit A is an ancestor of commit B
  {"type": "set-equal",   "a": {"path", "at", "where"?, "field"?}, "b": {...}} the same set of items in both places
P is relative to the project folder; a .jsonl path is read as a list of lines. A "supported" claim needs at least
one record, and every record must hold. An "unsupported" claim has no record and a "why"; the report must cite it as
[Cnn: unsupported]. A supported claim with no record is an ORPHAN.

Report documents cite claims as [Cnn] or [Cnn: unsupported]. A citation of a claim the graph does not have fails.
What it cannot check: a sentence in the report with no citation at all. That is read by eye.
Written by Claude Code on 2026-12-13.
"""
import argparse
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPORT = ["packet/evidence.md", "packet/artifact.md", "README.md"]
CITE = re.compile(r"\[(C\d{2,3})(: unsupported)?\]")


class Bad(Exception):
    pass


def load(root, path):
    p = Path(root) / path
    if not p.is_file():
        raise Bad(f"WRONG PATH: {path} does not exist")
    if path.endswith(".jsonl"):
        return [json.loads(x) for x in p.read_text(encoding="utf-8").splitlines() if x.strip()]
    if path.endswith(".json"):
        return json.loads(p.read_text(encoding="utf-8"))
    return p.read_text(encoding="utf-8")


def at(obj, keys, path):
    for k in keys:
        try:
            obj = obj[k]
        except (KeyError, IndexError, TypeError):
            raise Bad(f"WRONG PATH: {path} has no {keys!r}")
    return obj


def matches(item, where):
    if isinstance(where, dict):
        return isinstance(item, dict) and all(item.get(k) == v for k, v in where.items())
    return item == where


def values(root, spec):
    """The set of items at one location: a dict's keys, or a list's items (filtered by "where", mapped by "field")."""
    d = at(load(root, spec["path"]), spec.get("at", []), spec["path"])
    if isinstance(d, dict) and "field" not in spec:              # a dict's keys, filtered by their values
        return {json.dumps(k) for k, v in d.items() if "where" not in spec or matches(v, spec["where"])}
    items = list(d.values()) if isinstance(d, dict) else list(d)
    if "where" in spec:
        items = [x for x in items if matches(x, spec["where"])]
    return {json.dumps(at(x, spec["field"], spec["path"]) if "field" in spec else x, sort_keys=True) for x in items}


def check_item(root, e):
    t = e["type"]
    if t == "set-equal":
        a, b = values(root, e["a"]), values(root, e["b"])
        if not a or a != b:
            raise Bad(f"DOES NOT SUPPORT: {e['a']['path']} and {e['b']['path']} differ ({len(a ^ b)} items in only one)")
        return f"{e['a']['path']} and {e['b']['path']}: the same {len(a)} items"
    if t == "git-order":
        r = subprocess.run(["git", "merge-base", "--is-ancestor", e["before"], e["after"]], cwd=root, capture_output=True)
        if r.returncode != 0:
            raise Bad(f"DOES NOT SUPPORT: commit {e['before']} is not before {e['after']} in git")
        return f"git: {e['before']} precedes {e['after']}"
    if t == "file":
        if not (Path(root) / e["path"]).exists():
            raise Bad(f"WRONG PATH: {e['path']} does not exist")
        return f"{e['path']} exists"
    data = load(root, e["path"])
    if t == "text":
        if e["contains"] not in data:
            raise Bad(f"DOES NOT SUPPORT: {e['path']} does not contain {e['contains']!r}")
        return f"{e['path']} contains {e['contains']!r}"
    if t == "fingerprint":
        got = hashlib.sha256(json.dumps(data, sort_keys=True, separators=(",", ":"), ensure_ascii=False,
                                        allow_nan=False).encode("utf-8")).hexdigest()
        if got != e["equals"]:
            raise Bad(f"DOES NOT SUPPORT: {e['path']} fingerprint is {got}, not {e['equals']}")
        return f"{e['path']} fingerprint = {got[:12]}…"
    v = at(data, e.get("at", []), e["path"])
    where = f"{e['path']} {e.get('at', [])}"
    if t == "json":
        if "equals" in e and v != e["equals"]:
            raise Bad(f"DOES NOT SUPPORT: {where} is {v!r}, not {e['equals']!r}")
        if "contains" in e and e["contains"] not in v:
            raise Bad(f"DOES NOT SUPPORT: {where} does not contain {e['contains']!r}")
        if "length" in e and len(v) != e["length"]:
            raise Bad(f"DOES NOT SUPPORT: {where} has {len(v)} items, not {e['length']}")
        return f"{where} = {json.dumps(v, ensure_ascii=False)[:80]}"
    items = list(v.values()) if isinstance(v, dict) else list(v)
    if t == "count":
        n = sum(matches(x, e["where"]) for x in items)
        if n != e["equals"]:
            raise Bad(f"DOES NOT SUPPORT: {where}: {n} items match {e['where']!r}, not {e['equals']}")
        return f"{where}: {n} match {json.dumps(e['where'], ensure_ascii=False)}"
    if t == "all-match":
        sel = [x for x in items if matches(x, e["where"])] if "where" in e else items
        bad = [at(x, e["field"], e["path"]) for x in sel if not re.fullmatch(e["regex"], str(at(x, e["field"], e["path"])))]
        if not sel or bad:
            raise Bad(f"DOES NOT SUPPORT: {where}: {len(sel)} items, {len(bad)} do not match {e['regex']!r} {bad[:2]}")
        return f"{where}: all {len(sel)} match the pattern"
    raise Bad(f"unknown evidence type {t!r}")


def check(root, graph_path, reports):
    root = Path(root)
    graph = json.loads((root / graph_path).read_text(encoding="utf-8"))
    claims = {c["id"]: c for c in graph["claims"]}
    lines, fails = [], 0
    if len(claims) != len(graph["claims"]):
        lines.append("FAIL  duplicate claim IDs in the graph")
        fails += 1
    for c in graph["claims"]:
        ev = c.get("evidence", [])
        if c["status"] == "unsupported":
            ok = not ev and bool(c.get("why"))
            lines.append(f"{'UNSUPPORTED (marked)' if ok else 'FAIL'}  {c['id']}  {c['claim']}  -- {c.get('why', 'no reason given')}")
            fails += not ok
            continue
        if not ev:
            lines.append(f"FAIL  {c['id']}  ORPHAN: marked supported but no record supports it: {c['claim']}")
            fails += 1
            continue
        out = []
        for e in ev:
            try:
                out.append("ok: " + check_item(root, e))
            except Bad as b:
                out.append("FAIL: " + str(b))
        bad = [o for o in out if o.startswith("FAIL")]
        fails += bool(bad)
        lines.append(f"{'FAIL' if bad else 'SUPPORTED'}  {c['id']}  {c['claim']}")
        lines += ["        " + o for o in out]
    cited = {}
    for rp in reports:
        p = root / rp
        if not p.is_file():
            lines.append(f"FAIL  report document {rp} does not exist")
            fails += 1
            continue
        for n, line in enumerate(p.read_text(encoding="utf-8").splitlines(), 1):
            for m in CITE.finditer(line):
                cid, marked = m.group(1), bool(m.group(2))
                cited.setdefault(cid, []).append(f"{rp}:{n}")
                c = claims.get(cid)
                if c is None:
                    lines.append(f"FAIL  {rp}:{n} cites {cid}, which is not in the graph (a claim with no record)")
                    fails += 1
                elif (c["status"] == "unsupported") != marked:
                    lines.append(f"FAIL  {rp}:{n} cites {cid} as {'unsupported' if marked else 'supported'}, "
                                 f"but the graph says {c['status']}")
                    fails += 1
    for cid in claims:
        if cid not in cited:
            lines.append(f"INFO  {cid} is in the graph but not cited in {', '.join(reports)}")
    n_sup = sum(1 for c in graph["claims"] if c["status"] == "supported")
    n_uns = len(graph["claims"]) - n_sup
    lines.append(f"\n{len(claims)} claims ({n_sup} supported, {n_uns} marked unsupported), "
                 f"{sum(len(v) for v in cited.values())} citations in {len(reports)} documents, {fails} FAIL")
    return fails, lines, cited


def render(root, graph_path, cited, out):
    """A readable table of the graph, with links relative to the output file."""
    root = Path(root)
    graph = json.loads((root / graph_path).read_text(encoding="utf-8"))
    rel = Path(*[".."] * (len(Path(out).parts) - 1)) if len(Path(out).parts) > 1 else Path(".")
    rows = ["| ID | Claim | Label | Status | Evidence (the record, and what in it) | Cited in |", "|---|---|---|---|---|---|"]
    for c in graph["claims"]:
        ev = []
        for e in c.get("evidence", []):
            if e["type"] == "git-order":
                ev.append(f"git: `{e['before']}` before `{e['after']}`")
                continue
            if e["type"] == "set-equal":
                ev.append(f"the same set of items in [{Path(e['a']['path']).name}]({(rel / e['a']['path']).as_posix()}) "
                          f"`{e['a'].get('at')}` and [{Path(e['b']['path']).name}]({(rel / e['b']['path']).as_posix()}) `{e['b'].get('at')}`")
                continue
            what = {"json": lambda: f"`{e.get('at')}` {'= ' + json.dumps(e['equals'], ensure_ascii=False) if 'equals' in e else 'contains ' + repr(e.get('contains')) if 'contains' in e else 'has ' + str(e.get('length')) + ' items'}",
                    "count": lambda: f"`{e.get('at') or 'lines'}`: {e['equals']} match `{json.dumps(e['where'], ensure_ascii=False)}`",
                    "all-match": lambda: f"every `{e.get('at') or 'line'}` matching `{json.dumps(e.get('where'), ensure_ascii=False)}`: "
                                         f"`{e['field']}` matches `{e['regex'][:60]}`",
                    "text": lambda: f"contains \"{e['contains']}\"",
                    "fingerprint": lambda: f"canonical sha256 = `{e['equals'][:12]}…`",
                    "file": lambda: "exists"}[e["type"]]()
            ev.append(f"[{Path(e['path']).name}]({(rel / e['path']).as_posix()}): {what}".replace("|", "\\|"))
        status = c["status"] + ("" if c["status"] == "supported" else f": {c['why']}")
        rows.append(f"| {c['id']} | {c['claim'].replace('|', '/')} | {c['label']} | {status.replace('|', '/')} | "
                    f"{'<br>'.join(ev) or '—'} | {', '.join(sorted(set(x.split(':')[0] for x in cited.get(c['id'], [])))) or '—'} |")
    return "\n".join(rows) + "\n"


def main(argv=None):
    ap = argparse.ArgumentParser(description="Check the claim-to-evidence graph.")
    ap.add_argument("--root", default=str(HERE))
    ap.add_argument("--graph", default="claims/claim-graph.json")
    ap.add_argument("--report", nargs="*", default=REPORT)
    ap.add_argument("--render", help="also write the graph as a Markdown table to this file (relative to --root)")
    a = ap.parse_args(argv)
    fails, lines, cited = check(a.root, a.graph, a.report)
    print("\n".join(lines))
    if a.render:
        text = render(a.root, a.graph, cited, a.render)
        p = Path(a.root) / a.render
        head = p.read_text(encoding="utf-8").split("<!-- table -->")[0] if p.is_file() else ""
        p.write_text(head + "<!-- table -->\n" + text, encoding="utf-8")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
