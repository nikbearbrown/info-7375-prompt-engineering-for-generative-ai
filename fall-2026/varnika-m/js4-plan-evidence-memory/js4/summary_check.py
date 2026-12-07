"""S11: separate code that recomputes every number in summary.md and accepts or refuses the summary.

It imports nothing from the summary writer, the parser, the claim maker or the checker of claims. It decodes
the raw bodies itself (Day 1 from data/day1/, Day 2 from the files the trace names), counts verdicts in
checks.json, notes in the notes file, replies in claude/, and versions in the memory history.

    python3 -m js4.summary_check runs/RUN_ID/summary.md      # prints the verdict, writes nothing
"""

import gzip
import hashlib
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
P5 = {"budget.claude_calls_limit": 60, "budget.claude_seconds_limit": 900}  # PLAN.md P5
ALLOWED = re.compile(r"\d{4}-\d{2}-\d{2}(?:T\d{2}:?\d{2}:?\d{2}(?:\+\d{2}:\d{2}|Z)?)?|(?=[0-9a-f]*[a-f])[0-9a-f]{8,}"
                     r"|\bv\d+(?:\.\d+)*|\b(?:S|P|X|T|R|C|JS)\d+[a-z]?\b|\bday[12]\b|\b[Dd]ay [12]\b|\bjs\d\b|baseline-v\d"
                     r"|claude-[a-z]+-\d(?:-\d)*")


def _ids(system, body):
    data = json.loads(body.decode("utf-8"))
    jobs = data if system == "lever" else data["jobs"]
    return {str(j["id"]) for j in jobs}, {str(j["id"]): j.get("text") if system == "lever" else j.get("title")
                                          for j in jobs}


def _body(path, expected):
    body = gzip.decompress(Path(path).read_bytes())
    if hashlib.sha256(body).hexdigest() != expected:
        raise ValueError("%s does not hash to %s" % (path, expected))
    return body


def recompute(run_id, root=ROOT):
    root = Path(root)
    run_dir = root / "runs" / run_id
    record = json.loads((root / "jobs" / "runs" / ("%s.json" % run_id)).read_text(encoding="utf-8"))
    from js4.common import DAY1  # the recorded hashes only: constants, not code that computes anything
    day1, titles1 = {}, {}
    for key, (rel, sha, _count, _company) in DAY1.items():
        day1[key], titles1[key] = _ids(key.split("/")[0], _body(root / rel, sha))
    ok_boards = {b["key"] for b in record["boards"] if b["status"] == "ok"}
    day2, fetches = {}, 0
    for line in (root / record["files"]["trace"]).read_text(encoding="utf-8").splitlines():
        step = json.loads(line)
        if step["action"] != "fetch":
            continue
        fetches += 1
        result = step.get("result") or {}
        if step["board"] in ok_boards and result.get("http_status") == 200:
            day2[step["board"]], _ = _ids(step["board"].split("/")[0],
                                          _body(root / result["raw_file"], result["raw_sha256"]))
    values = {}
    for key, ids in day1.items():
        values["day1.%s" % key] = len(ids)
    for key, ids in day2.items():
        values["day2.%s" % key] = len(ids)
    both = [k for k in day1 if k in day2]
    for key in both:
        values["new.%s" % key] = len(day2[key] - day1[key])
        values["gone.%s" % key] = len(day1[key] - day2[key])
        values["still.%s" % key] = len(day1[key] & day2[key])
    every_board = set(day1) | {b["key"] for b in record["boards"]}
    values["diff.excluded"] = len(every_board - set(both))
    memory = json.loads((root / "state" / "memory.json").read_text(encoding="utf-8"))
    history = sorted((root / "state" / "history").glob("memory.v*.json"))
    values["memory.final_version"] = memory["version"] if len(history) == memory["version"] else "history has %d" % len(history)
    for key in memory["boards"]:
        values["memory.seen.%s" % key] = len(day1.get(key, set()) | day2.get(key, set()))
    shortlist = json.loads((run_dir / "shortlist.json").read_text(encoding="utf-8"))
    values["shortlist.jobs"] = len(shortlist)
    values["shortlist.postings"] = sum(len(e["ids"]) for e in shortlist)
    checks = json.loads((run_dir / "checks.json").read_text(encoding="utf-8"))["checks"]
    values["claims.total"] = len(checks)
    slug = {"supported": "supported", "not supported": "not_supported", "cannot tell": "cannot_tell",
            "unresolvable": "unresolvable"}
    for verdict, name in slug.items():
        values["claims.%s" % name] = len([c for c in checks if c["verdict"] == verdict])
    for kind in ("live", "new", "location", "sponsorship", "pay"):
        for verdict in ("supported", "not supported", "cannot tell"):
            values["claims.%s.%s" % (kind, slug[verdict])] = len(
                [c for c in checks if c["kind"] == kind and c["verdict"] == verdict])
    claims = json.loads((run_dir / "claims.json").read_text(encoding="utf-8"))
    values["pay.stated"] = len([c for c in claims if c["kind"] == "pay" and isinstance(c["value"], dict)])
    values["sponsorship.stated"] = len([c for c in claims if c["kind"] == "sponsorship" and c["value"] == "stated"])
    notes_file = json.loads((root / "state" / "notes.json").read_text(encoding="utf-8"))
    notes = [n for n in notes_file["notes"] if n.get("run_id") == run_id]
    b = [n for n in notes if n["worker"] == "B"]
    values["notes.worker_a"] = len([n for n in notes if n["worker"] == "A"])
    values["notes.worker_b.accepted"] = len([n for n in b if n["status"] == "accepted"])
    values["notes.worker_b.rejected"] = len([n for n in b if n["status"] in ("rejected", "error")])
    values["notes.worker_b.not_run"] = len([n for n in b if n["status"].startswith("not ")])
    values["notes.worker_b.match"] = len([n for n in b if n.get("verdict") == "MATCH"])
    values["notes.worker_b.not_match"] = len([n for n in b if n.get("verdict") == "NOT_MATCH"])
    log = (root / "state" / "notes.log.jsonl").read_text(encoding="utf-8").splitlines()
    accepted = len([1 for line in log if json.loads(line)["result"] == "accepted"])
    values["notes.final_version"] = notes_file["version"] if accepted == notes_file["version"] else \
        "log has %d accepted writes" % accepted
    replies = [json.loads(p.read_text(encoding="utf-8")) for p in sorted((run_dir / "claude").glob("*.json"))] \
        if (run_dir / "claude").exists() else []
    values["claude.calls"] = len(replies)
    values["claude.cost_usd"] = "%.2f" % sum((r.get("meta") or {}).get("total_cost_usd") or 0 for r in replies)
    clock = json.loads((run_dir / "s9-clock.json").read_text(encoding="utf-8"))
    values["claude.seconds"] = "%.1f" % (clock["seconds"] or 0)
    values.update(P5)
    values["budget.http_requests_used"] = fetches
    values["budget.http_requests_limit"] = record["budget"]["limits"]["requests"]
    context = {"day1": day1, "day2": day2, "titles1": titles1, "shortlist": shortlist, "checks": checks,
               "notes": notes, "excluded": every_board - set(both)}
    return values, context


def _rows(lines, header):
    """The rows of the table whose header line starts with `header`."""
    out, inside = [], False
    for line in lines:
        if line.startswith(header):
            inside = True
            continue
        if inside:
            if not line.startswith("|"):
                break
            if not line.startswith("|---"):
                out.append([c.strip() for c in line.strip().strip("|").split("|")])
    return out


def check(summary_text, run_id, root=ROOT):
    values, ctx = recompute(run_id, root)
    lines = summary_text.splitlines()
    results, problems = [], []
    for key, _what, written in _rows(lines, "| Key | What | Value |"):
        if key not in values:
            problems.append("%s: a number S11 cannot recompute" % key)
            results.append({"key": key, "written": written, "recomputed": None, "ok": False})
            continue
        ok = written == str(values[key])
        results.append({"key": key, "written": written, "recomputed": str(values[key]), "ok": ok})
        if not ok:
            problems.append("%s: written %s, recomputed %s" % (key, written, values[key]))
    for board, _reason in _rows(lines, "| Board | Reason |"):
        if board not in ctx["excluded"]:
            problems.append("excluded-board row %s: that board was not excluded" % board)
    for board, i, title in _rows(lines, "| Board | Id | Day 1 title |"):
        if not (i in ctx["day1"].get(board, set()) and i not in ctx["day2"].get(board, set())):
            problems.append("gone row %s %s: not in Day 1 and absent on Day 2" % (board, i))
        elif (ctx["titles1"][board].get(i) or "—").replace("|", "/") != title:
            problems.append("gone row %s %s: title differs" % (board, i))
    shortlist = {e["job"]: e for e in ctx["shortlist"]}
    a = {n["job"]: n for n in ctx["notes"] if n["worker"] == "A"}
    b = {n["job"]: n for n in ctx["notes"] if n["worker"] == "B"}
    for job, title, worker_a, worker_b, counts in _rows(lines, "| Job | Title | Worker A | Worker B | Claims |"):
        entry = shortlist.get(job)
        if entry is None:
            problems.append("shortlist row %s: not in shortlist.json" % job)
            continue
        mine = [c for c in ctx["checks"] if c["job"] == job]
        expected = " / ".join(str(len([c for c in mine if c["verdict"] == v]))
                              for v in ("supported", "not supported", "cannot tell"))
        bn = b.get(job, {})
        if ((entry["title"] or "—").replace("|", "/") != title or a.get(job, {}).get("outcome") != worker_a
                or (bn.get("verdict") or bn.get("status")) != worker_b or counts != expected):
            problems.append("shortlist row %s: differs from shortlist.json, the notes or checks.json" % job)
    for job in shortlist:  # section 8, row S8, S9 -> S10, S11: one Worker A note and one Worker B note or status
        if len([1 for n in ctx["notes"] if n["job"] == job and n["worker"] == "A"]) != 1 or \
                len([1 for n in ctx["notes"] if n["job"] == job and n["worker"] == "B"]) != 1:
            problems.append("%s: not exactly one Worker A note and one Worker B note or status" % job)
    for n, line in enumerate(lines, 1):
        if line.startswith("|"):
            continue
        rest = ALLOWED.sub("", line)
        if re.search(r"\d", rest):
            problems.append("line %d: a number outside the checked tables: %s" % (n, line.strip()[:100]))
    return {"run_id": run_id, "checker": "S11, js4/summary_check.py (separate code)",
            "verdict": "accepted" if not problems else "refused", "problems": problems, "numbers": results}


def main(argv=None):
    path = Path((argv or sys.argv[1:])[0])
    result = check(path.read_text(encoding="utf-8"), path.parent.name, path.resolve().parent.parent.parent)
    print("%s: %s" % (path, result["verdict"]))
    for problem in result["problems"]:
        print("  - " + problem)
    return 0 if result["verdict"] == "accepted" else 1


if __name__ == "__main__":
    sys.exit(main())
