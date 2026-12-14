"""S1 (load Day 1) and S3 (parse Day 2): the postings of each usable board, with their text and its hash.

The parser here uses JS2's reader (agent/boards.py, a byte-identical copy) and JS1's text function as JS3
kept it (js3/rule.py). The counts it is compared with at the S1 and S3 edges come from js4/checker.py.
"""

import json
from pathlib import Path

from agent.boards import normalize, parse_postings
from js3.rule import description_text
from js4 import checker
from js4.common import DAY1, DAY1_DATE, DAY1_LABEL, DAY1_RUN, ROOT, StopRun, day2_label, read_body, sha256


def postings_of(system, board_key, body, company):
    """Every posting with its position in the top-level list, its raw job, its text and the text's hash."""
    out = []
    for index, job in enumerate(parse_postings(system, body)):
        posting = normalize(system, job, company)
        text = description_text(posting["content"])
        posting.update(system=system, board=board_key, key="%s/%s" % (board_key, posting["id"]), index=index,
                       raw=job, text=text, text_sha256=sha256(text.encode("utf-8")))
        out.append(posting)
    return out


def board_view(key, label, run_id, day, raw_file, body, company):
    system = key.split("/")[0]
    postings = postings_of(system, key, body, company)
    ids = [p["id"] for p in postings]
    return {"key": key, "system": system, "usable": bool(postings), "label": label, "run_id": run_id, "day": day,
            "raw_file": raw_file, "body_sha256": sha256(body), "body": body, "postings": postings,
            "parser_count": len(postings), "unique_ids": sorted(set(ids)),
            "duplicate_ids": len(ids) - len(set(ids)), "company": company}


def load_day1(root=ROOT, day1=DAY1):
    """S1. Section 8, row S1: each body hash equals JS2's record and the counts are 677, 304, 33, or stop."""
    boards = {}
    for key, (rel, expected_sha, expected_count, company) in day1.items():
        path = Path(root) / rel
        if not path.exists():
            raise StopRun("S1 -> S4, S7", "Day 1 is not the data JS2 recorded: %s, %s, missing" % (rel, expected_sha))
        body = read_body(path)
        found = sha256(body)
        if found != expected_sha:
            raise StopRun("S1 -> S4, S7", "Day 1 is not the data JS2 recorded: %s, %s, %s" % (rel, expected_sha, found))
        count = checker.posting_count(key.split("/")[0], body)
        if count != expected_count:
            raise StopRun("S1 -> S4, S7", "Day 1 is not the data JS2 recorded: %s, %d postings, %d" % (
                rel, expected_count, count))
        boards[key] = board_view(key, DAY1_LABEL, DAY1_RUN, DAY1_DATE, rel, body, company)
    return boards


def _trace_hashes(trace_path):
    """raw_file -> raw_sha256, from the fetch lines of JS2's trace."""
    hashes = {}
    for line in Path(trace_path).read_text(encoding="utf-8").splitlines():
        step = json.loads(line)
        result = step.get("result") or {}
        if step.get("action") == "fetch" and result.get("raw_file"):
            hashes[result["raw_file"]] = result["raw_sha256"]
    return hashes


def load_day2(run_id, root=ROOT):
    """S3, after the run-level S2 rules (section 8): returns (usable boards, every board's status, the record)."""
    root = Path(root)
    record_path = root / "jobs" / "runs" / ("%s.json" % run_id)
    record = json.loads(record_path.read_text(encoding="utf-8"))
    if record.get("source") != "live":
        raise StopRun("S2, run-level", "run %s is %s, not a live run: Day 2 must be live" % (run_id, record.get("source")))
    if record["exit"] not in ("incomplete", "finished"):  # (a)
        raise StopRun("S2, run-level", "exit %s, reason %s, error_detail %s, not attempted %s" % (
            record["exit"], record.get("exit_reason"), record.get("error_detail"), record.get("not_attempted")))
    hashes = _trace_hashes(root / record["files"]["trace"])
    usable, statuses = {}, {}
    for board in record["boards"]:
        key = board["key"]
        statuses[key] = {"status": board["status"], "reason": board.get("reason"),
                         "http_status": board.get("http_status")}
        if board["status"] != "ok":
            continue  # board-level: not usable, excluded, its memory unchanged
        attempt = board["attempts"][-1]
        body = read_body(root / attempt["raw_file"])
        found, traced = sha256(body), hashes.get(attempt["raw_file"])
        if found != traced or found != attempt["raw_sha256"]:  # (b)
            raise StopRun("S2, run-level", "%s: stored body %s, trace %s" % (key, found, traced))
        view = board_view(key, day2_label(run_id), run_id, record["started_at"][:10], attempt["raw_file"], body,
                          board.get("company"))
        checker_count = checker.posting_count(key.split("/")[0], body)
        if checker_count != view["parser_count"]:  # S3 -> S4: excluded, not stopped
            statuses[key].update(status="excluded", reason="count mismatch %d vs %d" % (view["parser_count"],
                                                                                         checker_count))
            continue
        if view["usable"]:
            usable[key] = view
    if not any(key in usable for key in DAY1):  # (c)
        raise StopRun("S2, run-level", "no real board usable on Day 2")
    return usable, statuses, record
