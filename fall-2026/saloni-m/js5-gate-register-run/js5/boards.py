"""JS5: copied from ../js4-plan-evidence-memory/js4/boards.py on 2026-12-13; only the package name changed.

S1/S2: one watcher collects its boards. Parsers copied from ../js3-filter-tool-score/js3/collect.py.

collect_watcher(...) saves every raw response (gzip, with sha256) before parsing, and returns a
report per board. A board that fails, times out, or returns 0 jobs is `seen: False`. Nothing
downstream may read absence from a board that was not seen (PLAN.md section 5, row 1).

load_snapshot_boards(...) reads a saved JS3 snapshot instead of the network, for the seeded day 1.
"""
import gzip
import hashlib
import json
import os

from js5.text import plain_text

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


class BadData(ValueError):
    pass


def board_url(system, board):
    if system == "greenhouse":
        return f"https://boards-api.greenhouse.io/v1/boards/{board}/jobs?content=true"
    if system == "ashby":
        return f"https://api.ashbyhq.com/posting-api/job-board/{board}"
    raise ValueError(system)


def job_url(posting):
    """Per-job endpoint used by the liveness check (greenhouse only; Ashby's public API has none)."""
    if posting["system"] == "greenhouse":
        return f"https://boards-api.greenhouse.io/v1/boards/{posting['board']}/jobs/{posting['id']}"
    return None


def parse_greenhouse(board, data):
    out, dropped = [], 0
    for j in data["jobs"]:
        if not j.get("id") or not isinstance(j.get("title"), str):
            dropped += 1
            continue
        out.append({
            "uid": f"greenhouse:{board}:{j['id']}", "system": "greenhouse", "board": board, "id": str(j["id"]),
            "title": j["title"], "location": (j.get("location") or {}).get("name"),
            "department": ", ".join(d.get("name", "") for d in j.get("departments") or []) or None,
            "text": plain_text(j.get("content")), "url": j.get("absolute_url"), "updated_at": j.get("updated_at"),
            "remote_field": None,
        })
    return out, dropped


def parse_ashby(board, data):
    out, dropped = [], 0
    for j in data["jobs"]:
        if j.get("isListed") is False:
            continue
        if not j.get("id") or not isinstance(j.get("title"), str):
            dropped += 1
            continue
        text = j.get("descriptionPlain") or plain_text(j.get("descriptionHtml"))
        out.append({
            "uid": f"ashby:{board}:{j['id']}", "system": "ashby", "board": board, "id": str(j["id"]),
            "title": j["title"], "location": j.get("location"), "department": j.get("department"),
            "text": (text or "").strip(), "url": j.get("jobUrl"), "updated_at": j.get("publishedAt"),
            "remote_field": j.get("isRemote"),  # kept for the record; NOT used (C9: contradicts workplaceType)
            "workplace_type": j.get("workplaceType"),
        })
    return out, dropped


PARSE = {"greenhouse": parse_greenhouse, "ashby": parse_ashby}


def _parse(system, board, body):
    data = json.loads(body)
    if not isinstance(data, dict) or not isinstance(data.get("jobs"), list):
        raise BadData("no 'jobs' list")
    return PARSE[system](board, data)


def completeness(body, n_parsed, last_complete_count, max_drop=0.5):
    """Review item 4: a 200 is not a complete list. Returns None if complete, else the reason.
    Greenhouse states meta.total; Ashby states nothing, so only a sharp drop against the last
    complete fetch is caught there (a truncated list within the drop limit is NOT caught)."""
    data = json.loads(body)
    total = (data.get("meta") or {}).get("total")
    if total is not None and total != len(data["jobs"]):
        return f"incomplete: meta.total={total} but {len(data['jobs'])} jobs in the body"
    if last_complete_count and n_parsed < (1 - max_drop) * last_complete_count:
        return f"suspect: {n_parsed} postings, last complete fetch had {last_complete_count}"
    return None


def collect_watcher(watcher, system, boards, snap_dir, fetch, policy, timeout, budget, last_counts=None):
    """Returns (postings, reports). `budget` is a dict with a 'board_gets' counter it decrements.
    `last_counts`: board key -> posting count of the last complete fetch (from memory)."""
    last_counts = last_counts or {}
    postings, reports = [], []
    for board in boards:
        url = board_url(system, board)
        rec = {"watcher": watcher, "key": f"{system}:{board}", "url": url, "seen": False}
        if budget["board_gets"] <= 0:
            rec["status"] = "not run: board GET budget used up"
            reports.append(rec)
            continue
        budget["board_gets"] -= 1
        res = fetch(url, timeout)
        rec["http_status"] = res.status
        if res.error or res.status != 200:
            rec["status"] = f"failed: {res.error or 'HTTP ' + str(res.status)}"
            reports.append(rec)
            continue
        raw = os.path.join(snap_dir, "raw", f"{system}-{board}.json.gz")
        policy.write_bytes(raw, gzip.compress(res.body, mtime=0))
        rec.update(raw_file=os.path.relpath(raw, HERE), raw_sha256=hashlib.sha256(res.body).hexdigest(),
                   raw_bytes=len(res.body))
        try:
            items, rec["dropped"] = _parse(system, board, res.body)
        except (ValueError, BadData) as e:
            rec["status"] = f"failed: bad data ({e})"
            reports.append(rec)
            continue
        if not items:
            rec["status"] = "suspicious: 0 jobs"
            reports.append(rec)
            continue
        why = completeness(res.body, len(items), last_counts.get(rec["key"]))
        if why:
            rec["status"], rec["postings_in_body"] = why, len(items)
            reports.append(rec)
            continue
        rec.update(status="ok", seen=True, postings=len(items))
        postings.extend(items)
        reports.append(rec)
    return postings, reports


def load_snapshot_boards(watcher, system, boards, js3_snapshot):
    """Seeded day 1: the same parse, on raw responses JS3 saved. No network."""
    postings, reports = [], []
    with open(os.path.join(js3_snapshot, "collect_report.json"), encoding="utf-8") as f:
        collected_at = json.load(f)["collected_at"]
    for board in boards:
        raw = os.path.join(js3_snapshot, "raw", f"{system}-{board}.json.gz")
        with gzip.open(raw, "rb") as f:
            body = f.read()
        items, dropped = _parse(system, board, body)
        postings.extend(items)
        reports.append({"watcher": watcher, "key": f"{system}:{board}", "url": board_url(system, board),
                        "seen": bool(items), "status": "ok (seeded: saved JS3 response)", "postings": len(items),
                        "raw_file": os.path.relpath(raw, HERE), "raw_sha256": hashlib.sha256(body).hexdigest(),
                        "observed_utc": collected_at, "dropped": dropped})
    return postings, reports
