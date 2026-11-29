"""P6 independent checks and P10 report check (PLAN.md v2 + amendment; EVIDENCE-MATRIX.md).

recount_new parses the saved raw bodies itself and never uses the P3 diff code or diff.json.
numbers_from_trace counts trace events and never reads a report's own numbers."""
import json
from collections import Counter
from pathlib import Path


def listed_from_raw(raw_files):
    """{board prefix: set of keys} for every raw body that is a 200 with a non-empty jobs list."""
    out = {}
    for entry in raw_files:
        if entry["http_status"] != 200:
            continue
        try:
            data = json.loads(Path(entry["path"]).read_bytes())
        except (OSError, ValueError):
            continue
        jobs = data.get("jobs") if isinstance(data, dict) else None
        if not isinstance(jobs, list) or not jobs:
            continue
        prefix = f"{entry['system']}:{entry['board']}"
        out[prefix] = {f"{prefix}:{j.get('id')}" for j in jobs if isinstance(j, dict)}
    return out


def recount_new(raw_files, snapshot):
    remembered = set(snapshot["postings"])
    keys = set()
    for ids in listed_from_raw(raw_files).values():
        keys |= ids - remembered
    return sorted(keys)


def check_new(diff_new, recount):
    dupes = sorted(k for k, n in Counter(diff_new).items() if n > 1)
    missing = sorted(set(recount) - set(diff_new))
    extra = sorted(set(diff_new) - set(recount))
    if dupes or missing or extra:
        return {"verdict": "unverified", "rule": "NEW-recount",
                "reason": f"duplicated: {dupes}; missing from diff: {missing}; not in recount: {extra}"}
    return {"verdict": "verified", "rule": "NEW-recount",
            "reason": f"diff and independent recount agree on {len(recount)} new IDs"}


def numbers_from_trace(trace):
    counts = Counter(e.get("event") for e in trace)
    numbers = dict(counts)
    for e in trace:
        if e.get("event") == "claim":
            name = f"claims_{e.get('verdict')}"
            numbers[name] = numbers.get(name, 0) + 1
        if e.get("event") == "request":
            name = f"requests_{e.get('worker')}"
            numbers[name] = numbers.get(name, 0) + 1
        if e.get("event") == "board" and e.get("outcome") == "parsed":
            numbers["boards_parsed"] = numbers.get("boards_parsed", 0) + 1
        if e.get("event") == "check":
            name = f"checks_{e.get('outcome')}"
            numbers[name] = numbers.get(name, 0) + 1
    return numbers


def check_report(report, numbers, trace):
    """Every number in the report must equal P6's number and the trace recount."""
    recount = numbers_from_trace(trace)
    mismatches = []
    for name, value in sorted((report.get("numbers") or {}).items()):
        p6, tr = numbers.get(name, 0), recount.get(name, 0)
        if value != p6 or value != tr:
            mismatches.append({"name": name, "report": value, "p6": p6, "trace": tr})
    return {"withheld": bool(mismatches), "mismatches": mismatches, "checked": len(report.get("numbers") or {})}
