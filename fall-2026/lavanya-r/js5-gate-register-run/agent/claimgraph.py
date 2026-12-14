"""The claim-to-evidence graph: every claim in the final report points to a
record, and this checks that the record exists and says what it is cited for.

    python3 -B -m agent.claimgraph --claims claims/claims.json

claims/claims.json is a list of claims:
    id, text, status ("active" | "removed"), removed_reason (removed only),
    evidence: [{path, locator: {type, value[, equals]}, supports}]

path is relative to this folder (e.g. "out/eval/results.json") or reaches a
sibling folder of mine (e.g. "../js4-plan-evidence-memory/EVIDENCE.md"); it
must stay inside fall-2026/lavanya-r/. Locator types:
    json_key       dotted path into the JSON file exists ("totals.skip_rate",
                   list items by number: "items.0.id"); with "equals", the
                   value there must equal it
    line_contains  some line of the file contains value
    file_sha256    the file's sha256 equals value

An active claim with no evidence, or any evidence that fails, is
"unsupported". A removed claim is never checked; it is drawn dashed with its
removed_reason. Writes claims/graph.md (table + Mermaid). Exits 1 if any
active claim is unsupported.
"""

import argparse
import hashlib
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
BOUNDARY = ROOT.parent                      # fall-2026/lavanya-r/
_MISSING = object()


def resolve_path(rel, root=ROOT, boundary=BOUNDARY):
    """Return (path, None) or (None, reason). Refuses escaping paths."""
    if not rel or pathlib.PurePath(rel).is_absolute():
        return None, f"path must be relative: {rel!r}"
    p = (pathlib.Path(root) / rel).resolve()
    b = pathlib.Path(boundary).resolve()
    if p != b and b not in p.parents:
        return None, f"path leaves {b.name}/: {rel}"
    if not p.is_file():
        return None, f"file not found: {rel}"
    return p, None


def _json_get(data, dotted):
    cur = data
    for part in dotted.split("."):
        if isinstance(cur, dict) and part in cur:
            cur = cur[part]
        elif isinstance(cur, list) and part.isdigit() and int(part) < len(cur):
            cur = cur[int(part)]
        else:
            return _MISSING
    return cur


def check_evidence(ev, root=ROOT, boundary=BOUNDARY):
    """Return (ok, detail) for one evidence entry."""
    path, err = resolve_path(ev.get("path"), root, boundary)
    if err:
        return False, err
    loc = ev.get("locator") or {}
    kind, value = loc.get("type"), loc.get("value")
    if kind == "json_key":
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (ValueError, UnicodeDecodeError) as e:
            return False, f"not JSON: {e}"
        got = _json_get(data, str(value))
        if got is _MISSING:
            return False, f"json key not found: {value}"
        if "equals" in loc and got != loc["equals"]:
            return False, f"{value} is {got!r}, claim cites {loc['equals']!r}"
        return True, f"{value} = {got!r}"
    if kind == "line_contains":
        text = path.read_text(encoding="utf-8", errors="replace")
        for n, line in enumerate(text.splitlines(), 1):
            if str(value) in line:
                return True, f"line {n}"
        return False, f"no line contains {value!r}"
    if kind == "file_sha256":
        got = hashlib.sha256(path.read_bytes()).hexdigest()
        if got == value:
            return True, "sha256 matches"
        return False, f"sha256 is {got[:12]}…, claim cites {str(value)[:12]}…"
    return False, f"unknown locator type: {kind!r}"


def check_claims(claims, root=ROOT, boundary=BOUNDARY):
    results = []
    for c in claims:
        status = c.get("status", "active")
        row = {"id": c.get("id"), "text": c.get("text", ""),
               "status": status, "evidence": []}
        if status == "removed":
            row["verdict"] = "removed"
            row["removed_reason"] = c.get("removed_reason", "")
            row["evidence"] = [{"path": e.get("path"), "ok": None,
                                "detail": "not checked (removed)"}
                               for e in c.get("evidence", [])]
            results.append(row)
            continue
        evs = c.get("evidence") or []
        ok_all = bool(evs)
        for e in evs:
            ok, detail = check_evidence(e, root, boundary)
            ok_all = ok_all and ok
            row["evidence"].append({"path": e.get("path"), "ok": ok,
                                    "detail": detail,
                                    "supports": e.get("supports", "")})
        if not evs:
            row["evidence"].append({"path": None, "ok": False,
                                    "detail": "no record cited"})
        row["verdict"] = "supported" if ok_all else "unsupported"
        results.append(row)
    return results


def _esc(s):
    return str(s).replace("|", "\\|").replace("\n", " ")


def _mid(s):
    return "".join(ch if ch.isalnum() else "_" for ch in str(s))


def _mlabel(s, n=60):
    s = str(s).replace('"', "'").replace("\n", " ")
    return s if len(s) <= n else s[: n - 1] + "…"


def render_md(results):
    lines = ["# Claim-to-evidence graph", "",
             "Generated by `python3 -B -m agent.claimgraph --claims "
             "claims/claims.json` from `claims/claims.json`. Do not edit by "
             "hand.", "",
             "| claim | text | status | evidence | verdict |",
             "|---|---|---|---|---|"]
    for r in results:
        ev = "<br>".join(
            f"`{_esc(e['path'])}`: {_esc(e['detail'])}"
            if e["path"] else _esc(e["detail"]) for e in r["evidence"])
        verdict = r["verdict"]
        if verdict == "removed":
            verdict = f"removed: {_esc(r.get('removed_reason', ''))}"
        else:
            verdict = f"**{verdict}**"
        lines.append(f"| {_esc(r['id'])} | {_esc(r['text'])} | "
                     f"{r['status']} | {ev} | {verdict} |")
    n_act = sum(r["status"] != "removed" for r in results)
    n_uns = sum(r["verdict"] == "unsupported" for r in results)
    n_rem = sum(r["verdict"] == "removed" for r in results)
    lines += ["", f"Active claims: {n_act}. Unsupported: {n_uns}. "
              f"Removed: {n_rem}.", "", "```mermaid", "flowchart LR"]
    files = {}
    for r in results:
        cid = "C_" + _mid(r["id"])
        lines.append(f'  {cid}["{_mlabel(r["id"])}: {_mlabel(r["text"])}"]')
        for e in r["evidence"]:
            if not e["path"]:
                continue
            fid = files.setdefault(e["path"], f"F{len(files)}")
            arrow = "-.->" if r["verdict"] == "removed" else "-->"
            lines.append(f"  {cid} {arrow} {fid}")
        if r["verdict"] == "unsupported":
            lines.append(f"  class {cid} unsupported")
        elif r["verdict"] == "removed":
            lines.append(f"  class {cid} removed")
            rid = "R_" + _mid(r["id"])
            lines.append(f'  {rid}(["removed: '
                         f'{_mlabel(r.get("removed_reason", ""))}"])')
            lines.append(f"  {cid} -.- {rid}")
    for path, fid in files.items():
        lines.append(f'  {fid}[("{_mlabel(path, 70)}")]')
    lines += ["  classDef unsupported fill:#fdd,stroke:#c00,color:#900",
              "  classDef removed stroke-dasharray: 5 5,color:#666",
              "```", ""]
    return "\n".join(lines)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--claims", default="claims/claims.json")
    ap.add_argument("--out", default=None,
                    help="default: graph.md next to the claims file")
    a = ap.parse_args(argv)
    cpath = pathlib.Path(a.claims)
    if not cpath.is_absolute():
        cpath = ROOT / cpath
    claims = json.loads(cpath.read_text(encoding="utf-8"))
    results = check_claims(claims)
    out = pathlib.Path(a.out) if a.out else cpath.parent / "graph.md"
    out.write_text(render_md(results), encoding="utf-8")
    for r in results:
        print(f"{r['verdict']:<12} {r['id']}: {r['text']}")
    print(f"wrote {out}")
    return 1 if any(r["verdict"] == "unsupported" for r in results) else 0


if __name__ == "__main__":
    sys.exit(main())
