"""Optional S7 test: let Claude write the run's counts, then check them like any other claim.

    python3 -m agent.claude_summary out/<run>

One `claude -p` call (budget.json max_claude_calls; counted in out/<run>/claude/calls.json).
Claude gets the run's diff.json lists, liveness rows and per-board job counts
from report.json, and is asked to return the counts as JSON. Each number is
then checked by agent.verify.check_count against the recount from raw files.
A model reading the same files is the generator here, never the check.
Saves prompt, raw response, timestamp and check results in out/<run>/claude/.
"""

from __future__ import annotations

import json
import re
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

from agent import verify as V

NAMES = ["listed:total", "new", "not_listed", "unobserved", "liveness:live", "liveness:gone", "liveness:unknown"]


def main(argv=None) -> int:
    rd = Path((argv or sys.argv[1:])[0])
    budget = json.loads(Path("budget.json").read_text())
    cdir = rd / "claude"
    cdir.mkdir(exist_ok=True)
    calls_f = cdir / "calls.json"
    calls = json.loads(calls_f.read_text())["calls"] if calls_f.exists() else 0
    if calls >= budget["max_claude_calls"]:
        print(f"claude: skipped (budget: {calls} of {budget['max_claude_calls']} calls used)")
        return 0
    report = json.loads((rd / "report.json").read_text())
    diff = json.loads((rd / "diff.json").read_text())
    lv = [json.loads(l) for l in (rd / "liveness.jsonl").read_text().splitlines() if l.strip()]
    material = {
        "boards": [{"board": b["board"], "status": b["status"], "jobs": b.get("jobs")} for b in report["boards"]],
        "diff": {k: diff[k] for k in ("new", "relisted", "not_listed", "unobserved")},
        "liveness": [{"uid": r["uid"], "http": r["http"]} for r in lv if "uid" in r],
    }
    prompt = (
        "You are summarizing one run of a job-board watcher. Use only the JSON below. Do not use any tools.\n"
        "Return ONLY a JSON object with these integer keys: " + ", ".join(NAMES) + ".\n"
        "listed:total = sum of jobs over boards with status ok; new/not_listed/unobserved = number of uids in "
        "those diff lists; liveness:live = rows with http 200; liveness:gone = rows with http 404; "
        "liveness:unknown = other rows.\n\n" + json.dumps(material))
    at = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    (cdir / "prompt.txt").write_text(prompt + "\n")
    calls_f.write_text(json.dumps({"calls": calls + 1}) + "\n")
    p = subprocess.run(["claude", "-p", "--disallowedTools", "Bash,Edit,Write,Read,WebFetch,WebSearch"],
                       input=prompt, capture_output=True, text=True, timeout=180)
    (cdir / "response.txt").write_text(f"# received {at} (UTC request time), exit {p.returncode}\n" + p.stdout
                                       + ("\n# stderr\n" + p.stderr if p.stderr else ""))
    m = re.search(r"\{.*\}", p.stdout, re.S)
    if not m:
        print("claude: no JSON in response; nothing to check (see response.txt)")
        return 1
    got = json.loads(m.group(0))
    meta = json.loads((rd / "run.json").read_text())
    rc, *_ = V.recount(rd, meta["ok_boards"], meta["prev_raw_dir"], meta["prev_ok"],
                       [r for r in lv if "uid" in r])
    rows = [V.check_count({"id": f"claude:{k}", "kind": "count", "name": k, "value": got.get(k)}, rc) for k in NAMES]
    status = "verified" if all(r["result"] == "pass" for r in rows) else "WITHHELD"
    (cdir / "verify.json").write_text(json.dumps({"at": at, "status": status, "claude_said": got, "rows": rows},
                                                 indent=2) + "\n")
    print(f"claude summary ({at}): {status}")
    for r in rows:
        print(f"  {r['result']:4}  {r['id']}: claude {r['value']!r}, recount {r['rederived']!r}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
