"""Each claim in REPORT.md, traced to the saved records that support it: the claim-to-evidence
graph of the JS5 brief. Claude Code wrote this check on 2026-12-10. The graph itself,
claims/graph.json, is drafted from REPORT.md v0 after v0 is frozen.

claims/graph.json:
  {"report": "REPORT.md",
   "claims": [{"id": "C1", "claim": "<the sentence as REPORT.md states it, on one line>",
               "records": [
                 {"path": "runs/.../trace.json", "sha256": "<of the file as saved>",
                  "field": ["events", 0, "count"], "value": 631},
                 {"path": "runs/.../raw/x.body.gz", "sha256": "...",
                  "field": ["jobs"], "measure": "length", "value": 631},
                 {"path": "approvals/APPROVALS.md", "sha256": "...", "contains": "> Approved"}]}]}
Paths are relative to the folder that holds claims/ (the JS5 folder). A file whose name ends
in .gz is decompressed before it is read; its SHA-256 is of the file as saved. "measure":
"length" counts the items at the field instead of reading its value.

Each claim gets one or more of these:
- UNSUPPORTED: it lists no record.
- BROKEN: a record's file is missing, its SHA-256 differs from the graph's, or the field is
  not in it.
- MISMATCH: the value recomputed from a record differs from the graph's value; or the claim's
  own text does not state that value; or a text record does not contain its phrase.
- NOT IN REPORT: the claim's text is not in the report.
- SUPPORTED: none of the above.
A number is stated when it appears whole: "1,551" states 1551, "3.5" does not state 3, and a
digit inside a name ("JS3", "R1") states nothing. A word is stated when it appears as a whole
word, as written: "incomplete" does not state "complete". Line breaks and runs of spaces in
the report and in text records do not matter.

A supported claim traces to a saved record. That does not make the record true about the
world: a person still judges that. This script imports only the standard library.

Usage (from the JS5 folder):
  python3 -I checks/claim_graph.py claims/graph.json             the check
  python3 -I checks/claim_graph.py claims/graph.json --mermaid   the graph, as Mermaid
Exit 0: every claim is supported, or the diagram was drawn. Exit 1: at least one claim is
not supported. Exit 2: a usage error."""

import gzip
import hashlib
import json
import re
import sys
from decimal import Decimal
from pathlib import Path

_NUMBER = re.compile(r"(?<!\w)\d[\d,]*(?:\.\d+)?")


def _squash(text):
    return " ".join(text.split())


def _field_label(field):
    return "/".join(str(step) for step in field)


def _read(root, record):
    """-> (bytes, problem)."""
    path = root / record["path"]
    if not path.is_file():
        return None, "missing"
    data = path.read_bytes()
    if hashlib.sha256(data).hexdigest() != record["sha256"]:
        return None, "sha256 differs"
    return (gzip.decompress(data) if path.name.endswith(".gz") else data), None


def _at(value, field):
    """The value at field. A missing index or key raises IndexError or KeyError, both
    LookupErrors; a step into a number or a string raises TypeError, turned into one here."""
    for step in field:
        try:
            value = value[step]
        except TypeError:
            raise LookupError(step) from None
    return value


def _states(claim, value):
    if isinstance(value, str):
        return re.search(rf"(?<!\w){re.escape(value)}(?!\w)", claim) is not None
    numbers = {Decimal(token.replace(",", "")) for token in _NUMBER.findall(claim)}
    return Decimal(str(value)) in numbers


def problems_of(root, claim, report_text):
    """-> [(status, detail)]; empty when the claim is supported."""
    if not claim["records"]:
        return [("UNSUPPORTED", "lists no record")]
    found_problems = []
    for record in claim["records"]:
        label = record["path"]
        data, problem = _read(root, record)
        if problem:
            found_problems.append(("BROKEN", f"{label}: {problem}"))
            continue
        if "contains" in record:
            if record["contains"] not in _squash(data.decode("utf-8")):
                found_problems.append(("MISMATCH", f"{label} does not contain {record['contains']!r}"))
            continue
        try:
            value = _at(json.loads(data), record["field"])
        except LookupError:
            found_problems.append(("BROKEN", f"{label}: no field {_field_label(record['field'])}"))
            continue
        if record.get("measure") == "length":
            value = len(value)
        if value != record["value"]:
            found_problems.append(("MISMATCH", f"{label} {_field_label(record['field'])} is {value}, "
                                               f"the graph says {record['value']}"))
        elif not _states(claim["claim"], value):
            found_problems.append(("MISMATCH", f"the claim does not state {value}"))
    if claim["claim"] not in _squash(report_text):
        found_problems.append(("NOT IN REPORT", claim["claim"]))
    return found_problems


def _mermaid_label(text):
    return text.replace('"', "#quot;")


def mermaid(claims):
    lines = ["flowchart LR"]
    for claim in claims:
        cid = claim["id"]
        lines.append(f'  {cid}["{_mermaid_label(cid + ": " + claim["claim"])}"]')
        for number, record in enumerate(claim["records"], start=1):
            if "contains" in record:
                detail = f"contains {record['contains']}"
            else:
                counted = " (count)" if record.get("measure") == "length" else ""
                detail = f"{_field_label(record['field'])}{counted} = {record['value']}"
            label = _mermaid_label(record["path"] + "<br>" + detail)
            lines.append(f'  {cid} --> {cid}R{number}["{label}"]')
        if not claim["records"]:
            lines.append(f"  class {cid} unsupported")
    lines.append("  classDef unsupported stroke-dasharray: 5 5")
    return "\n".join(lines)


def _usage(problem):
    print(f"usage: python3 -I checks/claim_graph.py claims/graph.json [--mermaid] ({problem})",
          file=sys.stderr)
    return 2


def main(argv):
    draw = "--mermaid" in argv[1:]
    paths = [arg for arg in argv[1:] if arg != "--mermaid"]
    if len(paths) != 1:
        return _usage("give one graph file")
    graph_path = Path(paths[0])
    root = graph_path.parent.parent
    try:
        graph = json.loads(graph_path.read_text(encoding="utf-8"))
        claims = graph["claims"]
        report_text = (root / graph["report"]).read_text(encoding="utf-8")
    except (ValueError, KeyError, TypeError, OSError):
        return _usage("the graph must exist, parse, list its claims and name a report that exists")
    if draw:
        print(mermaid(claims))
        return 0
    unsupported = 0
    for claim in claims:
        found_problems = problems_of(root, claim, report_text)
        if not found_problems:
            print(f"SUPPORTED {claim['id']}: {claim['claim']}")
        for status, detail in found_problems:
            print(f"{status} {claim['id']}: {detail}")
        unsupported += bool(found_problems)
    print(f"claims: {len(claims) - unsupported} supported, {unsupported} not supported")
    return 1 if unsupported else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
