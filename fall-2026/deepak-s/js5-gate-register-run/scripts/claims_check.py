"""JS5 claim-to-evidence tool (brief Step 3). Reads a report, extracts each claim, resolves its
evidence markers against committed records, and writes the graph.

A claim is every bullet line ("- ...") of the report, and every other line that contains a digit,
except headings, table rules and blockquote lines ("> ...", used for the report's own front matter). A claim carries one or more markers:
  [evidence: PATH#/json/pointer = VALUE]   the JSON value at the pointer equals VALUE (as JSON or as text)
  [evidence: PATH:LINE "phrase"]           the phrase appears on that line of PATH
  [evidence: PATH "phrase"]                the phrase appears in PATH
  [evidence: commit HASH]                  HASH names a commit (git cat-file -e)
  [evidence: git COMMIT:REPOPATH "phrase"] the phrase appears in `git show COMMIT:REPOPATH` (an earlier assignment)
A claim with no marker, or with a marker that does not resolve, is UNSUPPORTED.

Run: python3 scripts/claims_check.py REPORT.md [--write]
--write regenerates CLAIMS.md (table section) and evidence/claims/graph.{json,md}.
Exit 0 only when no claim is UNSUPPORTED.
Written by Claude Code (claude-opus-5-5), 2026-12-13."""
import json
import re
import subprocess
import sys
from pathlib import Path

MARK = re.compile(r"\[evidence:\s*((?:[^\[\]]|\[\])+)\]")
PTR = re.compile(r"^(\S+?)#(/\S*)\s*=\s*(.+)$")
LINE = re.compile(r'^(\S+?):(\d+)\s+"(.+)"$')
PHRASE = re.compile(r'^(\S+?)\s+"(.+)"$')
COMMIT = re.compile(r"^commit\s+([0-9a-f]{7,40})$")
GITSHOW = re.compile(r'^git\s+([0-9a-f]{7,40}):(\S+)\s+"(.+)"$')


def pointer(doc, ptr):
    cur = doc
    for part in ptr.lstrip("/").split("/") if ptr != "/" else []:
        part = part.replace("~1", "/").replace("~0", "~")
        cur = cur[int(part)] if isinstance(cur, list) else cur[part]
    return cur


def resolve(marker, root):
    m = GITSHOW.match(marker)
    if m:
        commit, path, phrase = m.groups()
        r = subprocess.run(["git", "show", f"{commit}:{path}"], cwd=root, capture_output=True)
        ok = r.returncode == 0 and phrase in r.stdout.decode("utf-8", "replace")
        return ok, f"git show {commit}:{path}" + ("" if ok else " lacks the phrase or is missing")
    m = COMMIT.match(marker)
    if m:
        ok = subprocess.run(["git", "cat-file", "-e", m.group(1) + "^{commit}"], cwd=root, capture_output=True).returncode == 0
        return ok, f"commit {m.group(1)}" + ("" if ok else " not found")
    m = PTR.match(marker)
    if m:
        path, ptr, want = m.groups()
        p = Path(root) / path
        if not p.is_file():
            return False, f"{path} missing"
        try:
            got = pointer(json.loads(p.read_text(encoding="utf-8")), ptr)
        except (KeyError, IndexError, ValueError, TypeError):
            return False, f"{path}#{ptr} does not resolve"
        want = want.strip()
        same = json.dumps(got, sort_keys=True) == want or str(got) == want
        if not same:
            try:
                same = json.loads(want) == got
            except ValueError:
                pass
        return same, f"{path}#{ptr} = {json.dumps(got)[:80]}" + ("" if same else f" (claim says {want})")
    m = LINE.match(marker)
    if m:
        path, n, phrase = m.groups()
        p = Path(root) / path
        lines = p.read_text(encoding="utf-8").splitlines() if p.is_file() else []
        ok = 0 < int(n) <= len(lines) and phrase in lines[int(n) - 1]
        return ok, f"{path}:{n}" + ("" if ok else " lacks the phrase")
    m = PHRASE.match(marker)
    if m:
        path, phrase = m.groups()
        p = Path(root) / path
        ok = p.is_file() and phrase in p.read_text(encoding="utf-8", errors="replace")
        return ok, f"{path} contains the phrase" if ok else f"{path} lacks the phrase"
    return False, f"unreadable marker {marker!r}"


def claims(report_text):
    out = []
    for n, line in enumerate(report_text.splitlines(), 1):
        s = line.strip()
        if not s or s.startswith("#") or s.startswith("|---") or s.startswith(">"):
            continue
        if s.startswith("- ") or re.search(r"\d", MARK.sub("", s)):
            out.append((n, s))
    return out


def check(report, root="."):
    rows = []
    for n, s in claims(Path(report).read_text(encoding="utf-8")):
        marks = MARK.findall(s)
        text = MARK.sub("", s).strip(" -")
        if not marks:
            rows.append({"line": n, "claim": text, "records": [], "status": "UNSUPPORTED", "why": "no evidence marker"})
            continue
        res = [(mk.strip(), *resolve(mk.strip(), root)) for mk in marks]
        ok = all(r[1] for r in res)
        rows.append({"line": n, "claim": text, "records": [{"marker": r[0], "ok": r[1], "detail": r[2]} for r in res],
                     "status": "SUPPORTED" if ok else "UNSUPPORTED",
                     "why": "; ".join(r[2] for r in res if not r[1])})
    return rows


def write_outputs(report, rows, root="."):
    root = Path(root)
    (root / "evidence" / "claims").mkdir(parents=True, exist_ok=True)
    (root / "evidence" / "claims" / "graph.json").write_text(json.dumps({"report": report, "claims": rows}, indent=1) + "\n")
    g = ["# Claim-to-evidence graph (generated by scripts/claims_check.py)", "", "```mermaid", "graph LR"]
    for i, r in enumerate(rows):
        g.append(f'  C{i}["{report}:{r["line"]} {r["status"]}"]')
        for j, rec in enumerate(r["records"]):
            target = rec["marker"].split(" ")[0].split("#")[0]
            g.append(f'  C{i} -->|{"ok" if rec["ok"] else "broken"}| R{i}_{j}["{target}"]')
        if not r["records"]:
            g.append(f'  C{i} -.->|no record| NONE{i}["UNSUPPORTED"]')
    g.append("```")
    (root / "evidence" / "claims" / "graph.md").write_text("\n".join(g) + "\n")
    table = ["| # | report line | claim | record (path and pointer or line) | status |", "|---|---|---|---|---|"]
    for i, r in enumerate(rows, 1):
        recs = "<br>".join(x["marker"].replace("|", "/") for x in r["records"]) or "none"
        table.append(f"| {i} | {report}:{r['line']} | {r['claim'].replace('|', '/')} | {recs} | {r['status']} |")
    claims_md = root / "CLAIMS.md"
    head = "# CLAIMS.md: the claims in REPORT.md and the records behind them\n\n"
    tail = ""
    if claims_md.exists():
        cur = claims_md.read_text(encoding="utf-8")
        if "<!-- table -->" in cur and "<!-- /table -->" in cur:
            head = cur.split("<!-- table -->")[0]
            tail = cur.split("<!-- /table -->")[1]
    claims_md.write_text(head + "<!-- table -->\n" + "\n".join(table) + "\n<!-- /table -->" + tail)


def main(argv):
    if len(argv) < 2:
        print(__doc__)
        return 2
    report = argv[1]
    rows = check(report)
    if "--write" in argv:
        write_outputs(report, rows)
    bad = [r for r in rows if r["status"] == "UNSUPPORTED"]
    for r in bad:
        print(f"UNSUPPORTED {report}:{r['line']}: {r['claim'][:100]} ({r['why']})")
    print(f"claims_check: {len(rows)} claims, {len(rows) - len(bad)} supported, {len(bad)} UNSUPPORTED")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
