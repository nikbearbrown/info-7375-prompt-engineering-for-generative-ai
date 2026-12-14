"""The PRODUCER's Greenhouse parser and normalizer (S2/S3). The checks in rawread.py must not import this module.

A list response must be a JSON object with a `jobs` list and `meta.total`. Completeness is judged here
(PLAN.md section 3): duplicate ids, missing required fields, and meta.total disagreeing with the number of
jobs each make the board incomplete. Schema validity alone is not completeness.
"""
from __future__ import annotations

import json

REQUIRED = ("id", "title", "content", "location", "absolute_url", "updated_at")


class ParseError(ValueError):
    def __init__(self, kind: str, message: str):
        super().__init__(message)
        self.kind = kind


def parse_list(raw: bytes, board: str) -> dict:
    """{'postings': [...], 'meta_total': int|None, 'problems': [...]}. Raises ParseError if unusable."""
    try:
        data = json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ParseError("malformed-json", f"not UTF-8 JSON: {exc}") from None
    if not isinstance(data, dict) or not isinstance(data.get("jobs"), list):
        raise ParseError("invalid-schema", "response has no 'jobs' list")
    problems, postings, seen = [], [], set()
    for i, job in enumerate(data["jobs"]):
        if not isinstance(job, dict):
            problems.append(f"jobs[{i}] is not an object")
            continue
        missing = [f for f in REQUIRED if f not in job]
        if missing:
            problems.append(f"jobs[{i}] missing {missing}")
            continue
        if not isinstance(job["id"], int) or isinstance(job["id"], bool):
            problems.append(f"jobs[{i}] id is not an integer")
            continue
        pid = str(job["id"])
        if pid in seen:
            problems.append(f"duplicate id {pid}")
            continue
        seen.add(pid)
        postings.append(normalize(job, board))
    meta = data.get("meta")
    meta_total = meta.get("total") if isinstance(meta, dict) else None
    if not isinstance(meta_total, int):
        problems.append("meta.total missing or not an integer")
        meta_total = None
    elif meta_total != len(data["jobs"]):
        problems.append(f"meta.total {meta_total} != {len(data['jobs'])} jobs returned")
    return {"postings": postings, "meta_total": meta_total, "problems": problems}


def normalize(job: dict, board: str) -> dict:
    loc = job.get("location") if isinstance(job.get("location"), dict) else {}
    offices = [o for o in (job.get("offices") or []) if isinstance(o, dict)]
    return {
        "key": f"greenhouse/{board}/{job['id']}",
        "provider": "greenhouse",
        "board": board,
        "id": str(job["id"]),
        "title": job["title"] if isinstance(job["title"], str) else "",
        "location": {"name": loc.get("name") if isinstance(loc.get("name"), str) else None},
        "offices": [{"name": o["name"]} for o in offices if isinstance(o.get("name"), str) and o["name"].strip()],
        "content": job["content"] if isinstance(job["content"], str) else "",
        "absolute_url": job["absolute_url"] if isinstance(job["absolute_url"], str) else None,
        "updated_at": job["updated_at"] if isinstance(job["updated_at"], str) else None,
        "first_published": job.get("first_published") if isinstance(job.get("first_published"), str) else None,
    }
