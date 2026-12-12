"""Independent recomputation of one lookup run (R4, R5, R6 or a PLANTED copy).

It reads runs/ID/plan.json, runs/ID/trace.json and the saved answers under runs/ID/raw/ with
the standard library only, never jobwatch, so it shares no parser with the agent. For each
planned lookup it checks that the trace asked the planned address, that the saved answer
matches the SHA-256 in the trace, and that the recorded outcome is what the answer supports:
"open" needs HTTP 200 and an answer whose own "id" is the planned posting's; "not found" needs
HTTP 404. APPROVAL.md counts "a separate parser that reads the raw responses and imports no
jobwatch code" as independent recomputation of the recorded facts. It cannot tell whether the
board answered truthfully, only whether the record agrees with what was saved.

Usage (from the JS5 folder):  python3 -I checks/lookup_check.py runs/RUN_ID
Exit 0: every recorded outcome is supported (PASS). Exit 1: at least one is not (FAIL)."""

import gzip
import hashlib
import json
import re
import sys
from pathlib import Path

ADDRESS = re.compile(r"^https://boards-api\.greenhouse\.io/v1/boards/([a-z0-9]+)/jobs/([0-9]+)$")


def check_item(run_dir, planned, item):
    """-> (note or None, flags) for one planned lookup and its record."""
    name = f"{planned['board']} {planned['key']}"
    flags = []
    if item.get("url") != planned["url"]:
        flags.append(f"{name}: the trace says it asked {item.get('url')}; the plan planned {planned['url']}")
    match = ADDRESS.match(planned["url"])
    expected = match.group(2) if match else None
    outcome, status = item.get("outcome"), item.get("status")
    if not item.get("raw"):
        if outcome in ("open", "not found"):
            flags.append(f"{name}: recorded {outcome}, but no answer was saved")
        return (None if flags else f"{name}: planned {planned['url']}; no answer saved; recorded {outcome}"), flags
    body = gzip.decompress((run_dir / item["raw"]).read_bytes())
    if hashlib.sha256(body).hexdigest() != item.get("sha256"):
        flags.append(f"{name}: the saved answer {item['raw']} does not match the SHA-256 in the trace")
        return None, flags
    parts = [f"planned {planned['url']}", f"HTTP {status}"]
    if outcome == "open":
        try:
            found = json.loads(body)
        except ValueError:
            found = None
        named = str(found.get("id")) if isinstance(found, dict) else None
        if status != 200 or named != expected:
            own = found.get("absolute_url") if isinstance(found, dict) else None
            flags.append(f"{name}: recorded open, but the saved answer names posting {named} (its own address: "
                         f"{own}), not the planned posting {expected}; its SHA-256 matches the trace")
        parts.append(f"the saved answer names posting {named}")
    elif outcome == "not found" and status != 404:
        flags.append(f"{name}: recorded not found, but the answer's HTTP status is {status}")
    parts.append("SHA-256 matches")
    if flags:
        return None, flags
    return f"{name}: {'; '.join(parts)}; recorded {outcome}: supported", flags


def check(run_dir):
    run_dir = Path(run_dir)
    plan = json.loads((run_dir / "plan.json").read_text(encoding="utf-8"))["items"]
    trace = json.loads((run_dir / "trace.json").read_text(encoding="utf-8"))["items"]
    notes, flags = [], []
    if len(plan) != len(trace):
        flags.append(f"the trace has {len(trace)} record(s) for {len(plan)} planned lookup(s)")
    for planned, item in zip(plan, trace):
        note, found = check_item(run_dir, planned, item)
        if note:
            notes.append(note)
        flags += found
    return notes, flags


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if len(argv) != 1:
        print("usage: python3 -I checks/lookup_check.py runs/RUN_ID")
        return 2
    run_dir = Path(argv[0])
    notes, flags = check(run_dir)
    for note in notes:
        print(f"  {note}")
    for flag in flags:
        print(f"FLAG {flag}")
    if flags:
        print(f"FAIL: {len(flags)} recorded outcome(s) in {run_dir.as_posix()} not supported by the plan and the "
              "saved answers")
        return 1
    print(f"PASS: every recorded outcome in {run_dir.as_posix()} agrees with its plan and its saved answer")
    return 0


if __name__ == "__main__":
    sys.exit(main())
