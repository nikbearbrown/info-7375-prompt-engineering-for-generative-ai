"""The claim-to-evidence graph of JS5's final report (js5/REPORT.md).

Usage, from the repo root:

    python3 tools/claim_graph.py            # check every trace, rewrite js5/CLAIM-GRAPH.md
    python3 tools/claim_graph.py --check    # check only; exit 1 if CLAIM-GRAPH.md is out of date

What it reads: js5/REPORT.md (each claim is a line starting "- **C<n>.**"), js5/CLAIM-GRAPH.json (the edges, written
by hand), and every record the edges name. A claim is

- supported: it has at least one edge and every edge holds;
- unsupported: it has no edge in the graph;
- broken: an edge does not hold (a missing file, a quote not in it, a command that fails, a recomputation that
  disagrees).

Three kinds of edge:

- file + quote: the file exists and holds the quote, with runs of whitespace treated as one space (so a quote may
  cross a wrapped line). A .gz file is read uncompressed.
- command + expect: the command, run from the repo root with no network use of its own, exits 0 and its output holds
  the expected text.
- recompute "queue_still_listed": every posting in the queue file is in the run's saved answer, and every bound field
  (APPROVAL.md Section 2's nine keys, rebuilt with the gate's own bound_posting) is unchanged. This one edge uses the
  agent's code to rebuild the fields; the independent checker does not.

It also fails when a removed claim's text is back in the report, or when the graph names a claim the report does not
have. Exit 0: every claim in the report is supported. Exit 1: otherwise. It writes only js5/CLAIM-GRAPH.md.
"""

import gzip
import json
import re
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
REPORT = REPO / "js5" / "REPORT.md"
GRAPH = REPO / "js5" / "CLAIM-GRAPH.json"
OUT = REPO / "js5" / "CLAIM-GRAPH.md"
CLAIM_LINE = re.compile(r"^- \*\*(C\d+)\.\*\* (.+)$")


def squash(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


def read_text(path: Path) -> str:
    data = path.read_bytes()
    if path.suffix == ".gz":
        data = gzip.decompress(data)
    return data.decode("utf-8")


def report_claims(text: str) -> dict:
    claims = {}
    for line in text.splitlines():
        found = CLAIM_LINE.match(line)
        if found:
            if found.group(1) in claims:
                raise SystemExit(f"{found.group(1)} appears twice in the report")
            claims[found.group(1)] = found.group(2)
    return claims


def check_file(edge: dict) -> tuple:
    path = REPO / edge["file"]
    if not path.is_file():
        return False, f"{edge['file']}: file missing"
    if squash(edge["quote"]) not in squash(read_text(path)):
        return False, f"{edge['file']}: quote not found"
    return True, f"{edge['file']} holds the quote"


def check_command(edge: dict) -> tuple:
    shown = " ".join(edge["command"])
    done = subprocess.run(edge["command"], cwd=REPO, capture_output=True, text=True, timeout=600)
    output = done.stdout + done.stderr
    if done.returncode != 0:
        return False, f"`{shown}` exited {done.returncode}"
    if edge["expect"] not in output:
        return False, f"`{shown}`: output lacks {edge['expect']!r}"
    return True, f"`{shown}` exited 0 and printed {edge['expect']!r}"


def queue_still_listed(edge: dict) -> tuple:
    sys.path.insert(0, str(REPO))
    from job_agent import approval

    queue = json.loads((REPO / edge["queue"]).read_text())
    answers = {}
    for gz in sorted((REPO / edge["run"] / "boards").glob("*/attempt-*.json.gz")):
        system, board = gz.parent.name.split("-", 1)
        body = json.loads(read_text(gz))
        listed = body.get("jobs", []) if isinstance(body, dict) else body
        answers[board] = (system, {str(p.get("id")): p for p in listed})
    problems = []
    for posting in queue["postings"]:
        system, listed = answers.get(posting["board"], (None, {}))
        raw = listed.get(posting["id"])
        if raw is None:
            problems.append(f"{posting['title']}: not in the saved answer")
            continue
        now = approval.bound_posting(system, posting["board"], raw)
        changed = approval.changed_fields(posting, now)
        if changed:
            problems.append(f"{posting['title']}: changed {', '.join(changed)}")
    if problems:
        return False, "; ".join(problems)
    return True, (f"recomputed: all {len(queue['postings'])} postings in {edge['queue']} are in "
                  f"{edge['run']}'s saved answer, every bound field unchanged")


def check_edge(edge: dict) -> tuple:
    if "file" in edge:
        return check_file(edge)
    if "command" in edge:
        return check_command(edge)
    if edge.get("recompute") == "queue_still_listed":
        return queue_still_listed(edge)
    return False, f"unknown edge {edge}"


def cell(text: str) -> str:
    return text.replace("|", "\\|")


def main(argv: list) -> int:
    claims = report_claims(REPORT.read_text())
    graph = json.loads(GRAPH.read_text())
    edges = {c["id"]: c.get("evidence", []) for c in graph["claims"]}
    rows, failing = [], []
    for cid, text in claims.items():
        if not edges.get(cid):
            status, notes = "unsupported", ["no record in the graph"]
        else:
            results = [check_edge(e) for e in edges[cid]]
            status = "supported" if all(ok for ok, _ in results) else "broken"
            notes = [note for _, note in results]
        if status != "supported":
            failing.append(cid)
        rows.append((cid, text, status, notes))
    extra = sorted(set(edges) - set(claims))
    report_text = squash(REPORT.read_text())
    back = [r["id"] for r in graph.get("removed", []) if squash(r["text"]) in report_text]

    lines = ["# The claim-to-evidence graph of js5/REPORT.md", "",
             "Written by `python3 tools/claim_graph.py` from [REPORT.md](REPORT.md) and the hand-written edges in "
             "[CLAIM-GRAPH.json](CLAIM-GRAPH.json). Each row is one claim and the records it was checked against "
             "on this run. A claim with no record would be marked unsupported; a record that does not hold, broken.",
             "", "| Claim | Text | Status | Records checked |", "|---|---|---|---|"]
    for cid, text, status, notes in rows:
        lines.append(f"| {cid} | {cell(text)} | **{status}** | {cell('<br>'.join(notes))} |")
    lines += ["", f"**{len(rows) - len(failing)} of {len(rows)} claims supported; "
              f"{sum(r[2] == 'unsupported' for r in rows)} unsupported; {sum(r[2] == 'broken' for r in rows)} broken.**",
              "", "## The claim removed", "",
              "| Was | Text | Why it was removed |", "|---|---|---|"]
    for r in graph.get("removed", []):
        lines.append(f"| {cell(r['id'])} | {cell(r['text'])} | {cell(r['why'])} |")
    lines += ["", "Its text is checked to be absent from the report on every run." if not back else
              f"Its text is back in the report: {', '.join(back)}.", ""]
    page = "\n".join(lines)

    for note in ([f"graph names {c}, which the report does not have" for c in extra]
                 + [f"removed claim back in the report: {c}" for c in back]):
        print("FAIL ", note)
    for cid, _, status, notes in rows:
        print(f"{status:12} {cid}  " + "; ".join(notes))
    if "--check" in argv:
        if not OUT.is_file() or OUT.read_text() != page:
            print("FAIL  js5/CLAIM-GRAPH.md is out of date: run python3 tools/claim_graph.py")
            return 1
    else:
        OUT.write_text(page)
    return 1 if failing or extra or back else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
