"""The claim-to-evidence graph's checker (brief Step 3.2). Reads claims/claims.json, opens each claim's record and
checks it; writes claims/CHECK.md (table + Mermaid graph) and claims/check-result.json. Also checks that every
relative Markdown link in packet/ and the top-level documents resolves to an existing file (a link is a claim).
Offline. Exit 0 every supported claim holds and every link resolves · 1 otherwise.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

from .canon import write_json

LINK = re.compile(r"\]\(([^)#\s]+)(?:#[^)]*)?\)")


def _check(root: Path, c: dict) -> tuple:
    k = c["check"]
    t = k["type"]
    if t == "unsupported":
        return "unsupported", k["why"], []
    if t == "gatelog":
        p = root / "approvals/gate-log.jsonl"
        ev = [json.loads(l) for l in p.read_text().splitlines() if l.strip()]
        hit = [e for e in ev if e["event"] == k["event"] and e.get("fingerprint") == k["fingerprint"] and e["utc"] == k["utc"]]
        return ("supported" if hit else "contradicted"), f"{len(hit)} matching event(s)", ["approvals/gate-log.jsonl"]
    if t == "hosts":
        bad, n = [], 0
        for rel in k["paths"]:
            for line in (root / rel).read_text().splitlines():
                url = json.loads(line).get("url") if line.strip() else None
                if url:
                    n += 1
                    if url.split("/")[2] != k["host"]:
                        bad.append(url)
        return ("supported" if n and not bad else "contradicted"), f"{n} requests, {len(bad)} elsewhere", k["paths"]
    path = root / k["path"]
    if not path.exists():
        return "no-record", f"{k['path']} missing", [k["path"]]
    text = path.read_text(encoding="utf-8")
    if t == "decisions":
        d = json.loads(text)
        keep = sum(1 for x in d if x["decision"] == "KEEP")
        ok = len(d) == k["total"] and keep == k["keep"]
        return ("supported" if ok else "contradicted"), f"{keep} KEEP of {len(d)}", [k["path"]]
    missing = [s for s in k.get("all", []) + k.get("contains", []) if s not in text]
    paths = [k["path"]]
    if k.get("also"):
        paths.append(k["also"])
        missing += [s for s in k.get("all", []) if s not in (root / k["also"]).read_text()]
    if t == "json":
        d = json.loads(text)
        missing += [f"{key}={val!r} (is {d.get(key)!r})" for key, val in k["equals"].items() if d.get(key) != val]
    return ("supported" if not missing else "contradicted"), ("all found" if not missing else f"not found: {missing}"), paths


def links(root: Path) -> list:
    out = []
    # every Markdown file in the folder (was: top level, packet/ and claims/ only; changed after the
    # independent verification at 56f280f9 asked for packet and project-wide counts separately)
    files = sorted(p for p in root.rglob("*.md") if "__pycache__" not in p.parts)
    for f in files:
        for m in LINK.finditer(f.read_text(encoding="utf-8")):
            target = m.group(1)
            if re.match(r"^[a-z]+:", target):
                continue
            ok = (f.parent / target).resolve().exists()
            out.append({"from": str(f.relative_to(root)), "to": target, "resolves": ok})
    return out


def run_check(root: Path) -> int:
    root = Path(root)
    spec = json.loads((root / "claims/claims.json").read_text())
    rows = []
    for c in spec["claims"]:
        result, detail, paths = _check(root, c)
        rows.append({"id": c["id"], "claim": c["claim"], "result": result, "detail": detail, "records": paths})
    lk = links(root)
    bad_links = [l for l in lk if not l["resolves"]]
    ok = all(r["result"] in ("supported", "unsupported") for r in rows) and not bad_links
    write_json(root / "claims/check-result.json", {"claims": rows, "removed": spec["removed"], "links": lk,
                                                   "ok": ok})
    md = ["# Claim-to-evidence check", "",
          "Written by `python3 -m agent5 claimcheck` from `claims/claims.json`. Each supported claim was checked "
          "against the record named here; unsupported claims have no record and stay marked.", "",
          "| ID | Claim | Result | Record | Check |", "|---|---|---|---|---|"]
    for r in rows:
        md.append(f"| {r['id']} | {r['claim']} | **{r['result']}** | {', '.join(f'`{p}`' for p in r['records']) or '—'} | {r['detail']} |")
    md += ["", "## Removed orphan claim", ""]
    md += [f"- **{o['id']}** {o['claim']} {o['why']}" for o in spec["removed"]]
    md += ["", "## Graph", "", "```mermaid", "graph LR"]
    rid = {}
    for r in rows:
        node = f'{r["id"]}["{r["id"]} {r["result"]}"]'
        if r["records"]:
            for p in r["records"]:
                rid.setdefault(p, f"R{len(rid) + 1}")
                md.append(f'  {node} --> {rid[p]}["{p}"]')
        else:
            md.append(f"  {node} --> NONE[no record]")
    in_packet = [l for l in lk if l["from"].startswith("packet/")]
    md += ["```", "", f"## Links: {len(lk)} relative links in all Markdown files of the folder, {len(bad_links)} broken",
           "", f"- packet/ alone: {len(in_packet)} links, {len([l for l in in_packet if not l['resolves']])} broken"]
    md += [f"- broken: `{l['from']}` → `{l['to']}`" for l in bad_links]
    (root / "claims/CHECK.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print(f"claims: {sum(r['result'] == 'supported' for r in rows)} supported, "
          f"{sum(r['result'] == 'unsupported' for r in rows)} unsupported, "
          f"{sum(r['result'] not in ('supported', 'unsupported') for r in rows)} failing; "
          f"links: {len(lk)} project-wide ({len([l for l in lk if l['from'].startswith('packet/')])} in packet/), "
          f"broken {len(bad_links)}")
    return 0 if ok else 1
