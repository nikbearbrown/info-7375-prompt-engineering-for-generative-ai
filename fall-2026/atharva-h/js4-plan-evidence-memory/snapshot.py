"""Snapshots: the frozen baseline (S1) and today's collection (S3), each tied to its raw files.

A snapshot is {board key: {"status", "ids", "postings", "raw", "sha256", "fetched", "source_run", ...}}.

S3's two independent checks (PLAN.md E3):
- count_and_schema(): reads the raw JSON with json.loads only, NOT the adapters, finds the expected
  top-level shape, and counts job objects and their ids. Its count must equal the parser's count of
  unique ids. On Greenhouse, meta.total must agree when present. (Minor point b: the id check is no
  longer circular.)
- identity_audit(): re-reads the saved Greenhouse _board.json.gz and compares its `name` with the
  configured employer, using its own comparison, not loop.same_employer. (Minor point c.)
"""
import gzip
import hashlib
import json
import re

import adapters


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def board_key(board):
    return f"{board['system']}/{board['token']}"


def file_stem(board):
    return f"{board['system']}_{board['token']}"


def count_and_schema(system, body):
    """(count of job objects, set of ids, problem or None), from the raw JSON alone."""
    try:
        data = json.loads(body)
    except ValueError as e:
        return None, None, f"not JSON: {e}"
    if system in ("greenhouse", "ashby"):
        if not isinstance(data, dict) or not isinstance(data.get("jobs"), list):
            return None, None, "expected an object with a 'jobs' list"
        jobs = data["jobs"]
    elif system == "lever":
        if not isinstance(data, list):
            return None, None, "expected a list of postings"
        jobs = data
    else:
        return None, None, f"unknown system {system}"
    ids = [j.get("id") for j in jobs if isinstance(j, dict)]
    if len(ids) != len(jobs) or any(i in (None, "") for i in ids):
        return None, None, "a job object has no id"
    if len(set(map(str, ids))) != len(ids):
        return None, None, "duplicate job ids in the response"
    if system == "greenhouse":
        total = (data.get("meta") or {}).get("total")
        if total is not None and total != len(jobs):
            return None, None, f"meta.total is {total} but the response has {len(jobs)} jobs"
    return len(jobs), {str(i) for i in ids}, None


def squash(s):
    return re.sub(r"[^a-z0-9]", "", (s or "").lower())


def identity_audit(board, board_body):
    """None if the saved board name matches the configured employer, else the problem."""
    try:
        name = json.loads(board_body).get("name")
    except (ValueError, AttributeError):
        return "saved board-name response is not a JSON object"
    if not name:
        return "saved board-name response has no name"
    return None if squash(name) == squash(board["employer"]) else (
        f"saved board name {name!r} does not match the configured employer {board['employer']!r}")


def parse_board(board, compressed):
    """Parse one saved job response. Returns (entry fields, problem or None)."""
    body = gzip.decompress(compressed)
    try:
        postings = adapters.parse({"system": board["system"]}, body)
    except adapters.ParseError as e:
        return None, f"unparseable: {e}"
    count, raw_ids, problem = count_and_schema(board["system"], body)
    if problem:
        return None, f"schema check: {problem}"
    ids = [str(p["id"]) for p in postings]
    if len(set(ids)) != len(ids) or count != len(set(ids)) or raw_ids != set(ids):
        return None, f"schema check: parser found {len(set(ids))} ids, the raw JSON has {count}"
    for p in postings:
        p["id"] = str(p["id"])
        p["board"] = board_key(board)
        p["key"] = f"{board_key(board)}/{p['id']}"
    return {"ids": sorted(ids), "postings": postings, "sha256": sha256(compressed),
            "bytes": len(compressed)}, None


def baseline(tools, manifest, boards):
    """S1: the frozen baseline, checked file by file against the manifest (E1)."""
    by_file = {e["copy"]: e for e in manifest["entries"]}
    snap, problems = {}, []
    for board in boards:
        key = board_key(board)
        jobs = [e for e in manifest["entries"] if e["board"] == key and e["kind"] == "jobs"]
        if len(jobs) != 1:
            problems.append(f"{key}: {len(jobs)} job files in the manifest")
            continue
        entry = jobs[0]
        tampered = False
        for e in [x for x in manifest["entries"] if x["board"] == key]:
            data = tools.read_bytes(e["copy"])
            if sha256(data) != e["sha256"] or len(data) != e["size"] or len(data) != e["trace_stored_bytes"]:
                problems.append(f"{e['copy']}: does not match the manifest (sha256, size, or JS3 trace size)")
                tampered = True
        if tampered:
            continue  # never parse a file that failed E1: a changed file may not even decompress
        fields, problem = parse_board(board, tools.read_bytes(entry["copy"]))
        if problem:
            problems.append(f"{key}: {problem}")
            continue
        snap[key] = dict(fields, status="ok", raw=entry["copy"], fetched=entry["fetched"],
                         source_run=entry["source_run"], label="seeded from JS3 raw (frozen baseline)")
        assert by_file[entry["copy"]] is entry
    return snap, problems


def fresh(tools, run_dir, run_id, boards, results):
    """S3: today's snapshot from S2's saved files, with the count/schema check and the identity audit."""
    snap = {}
    for board in boards:
        key = board_key(board)
        r = results.get(key)
        if not r or r["status"] != "ok":
            snap[key] = {"status": "failed", "reason": (r or {}).get("reason", "not attempted"), "ids": None}
            continue
        if board["system"] == "greenhouse":
            problem = identity_audit(board, gzip.decompress(tools.read_bytes(f"{run_dir}/raw/{file_stem(board)}_board.json.gz")))
            if problem:
                snap[key] = {"status": "failed", "reason": f"identity audit: {problem}", "ids": None}
                continue
        raw = f"{run_dir}/raw/{file_stem(board)}.json.gz"
        fields, problem = parse_board(board, tools.read_bytes(raw))
        if problem:
            snap[key] = {"status": "failed", "reason": problem, "ids": None}
            continue
        snap[key] = dict(fields, status="ok", raw=raw, fetched=run_id[:10], source_run=run_id, label="fresh")
    return snap
