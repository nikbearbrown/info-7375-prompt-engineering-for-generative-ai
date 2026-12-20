"""Exact schemas for the two shared memories. Readers reject unknown fields, wrong types and oversize strings
(PLAN.md section 2, "Untrusted text"). Posting text is only ever a JSON string value in a known field.
"""
from __future__ import annotations

MAX_TEXT = 2000
MODES = ("live", "seeded", "historical")
BOARD_STATUS = ("complete", "incomplete", "failed")
POSTING_STATUS = ("listed", "not-observed-needs-recheck", "verified-not-listed", "remembered-seen")


def _exact(obj, keys, where):
    if not isinstance(obj, dict):
        raise ValueError(f"{where} must be an object")
    if set(obj) != set(keys):
        raise ValueError(f"{where} must have exactly {sorted(keys)}, got {sorted(obj)}")


def _str(v, where, nullable=False, limit=MAX_TEXT):
    if v is None and nullable:
        return
    if not isinstance(v, str):
        raise ValueError(f"{where} must be a string")
    if len(v) > limit:
        raise ValueError(f"{where} longer than {limit} characters")


def _int(v, where, nullable=False):
    if v is None and nullable:
        return
    if not isinstance(v, int) or isinstance(v, bool):
        raise ValueError(f"{where} must be an integer")


def _top(doc, extra_keys):
    _exact(doc, ("schema_version", "revision", "namespace") + tuple(extra_keys), "document")
    if doc["schema_version"] != 1:
        raise ValueError("schema_version must be 1")
    _int(doc["revision"], "revision")
    _str(doc["namespace"], "namespace", limit=100)


# ---------------------------------------------------------------- shared notes (S2 watchers write, S3 reads)
BOARD_NOTE = ("watcher", "run_id", "mode", "observed_utc", "status", "count", "meta_total", "source_sha256",
              "source_raw", "problems")
POSTING_NOTE = ("key", "board", "id", "title", "location", "updated_at", "source_sha256", "run_id", "watcher")


def validate_notes(doc) -> None:
    _top(doc, ("boards", "postings"))
    if not isinstance(doc["boards"], dict) or not isinstance(doc["postings"], dict):
        raise ValueError("boards and postings must be objects")
    for bk, n in doc["boards"].items():
        _exact(n, BOARD_NOTE, f"boards[{bk}]")
        for f in ("watcher", "run_id", "observed_utc"):
            _str(n[f], f"boards[{bk}].{f}", limit=200)
        if n["mode"] not in MODES or n["status"] not in BOARD_STATUS:
            raise ValueError(f"boards[{bk}]: bad mode/status")
        _int(n["count"], f"boards[{bk}].count", nullable=True)
        _int(n["meta_total"], f"boards[{bk}].meta_total", nullable=True)
        _str(n["source_sha256"], f"boards[{bk}].source_sha256", nullable=True, limit=64)
        _str(n["source_raw"], f"boards[{bk}].source_raw", nullable=True, limit=300)
        if not isinstance(n["problems"], list) or not all(isinstance(p, str) and len(p) <= MAX_TEXT
                                                          for p in n["problems"]):
            raise ValueError(f"boards[{bk}].problems must be a list of short strings")
    for key, p in doc["postings"].items():
        _exact(p, POSTING_NOTE, f"postings[{key!r}]")
        if p["key"] != key or key != f"greenhouse/{p['board']}/{p['id']}":
            raise ValueError(f"postings[{key!r}]: key must be greenhouse/<board>/<id>")
        for f in ("board", "id", "source_sha256", "run_id", "watcher"):
            _str(p[f], f"postings[{key!r}].{f}", limit=200)
        _str(p["title"], f"postings[{key!r}].title")
        _str(p["location"], f"postings[{key!r}].location", nullable=True)
        _str(p["updated_at"], f"postings[{key!r}].updated_at", nullable=True, limit=100)


# ---------------------------------------------------------------- seen-postings memory (only S7 writes)
OBS = ("run_id", "mode", "observed_utc", "source_sha256", "source_raw", "count")
OBS_REF = ("run_id", "mode", "observed_utc", "source_sha256")
CHECK = ("run_id", "mode", "checked_utc", "url", "http_status", "response_sha256")
POSTING = ("key", "board", "id", "title", "status", "first_observed", "last_observed", "not_observed_since",
           "verified_live_at", "verified_absent_at", "source_note")


def _obs_ref(v, where, keys=OBS_REF, nullable=True):
    if v is None and nullable:
        return
    _exact(v, keys, where)
    if v["mode"] not in MODES:
        raise ValueError(f"{where}.mode must be one of {MODES}")
    for f in keys:
        if f in ("count", "http_status"):
            _int(v[f], f"{where}.{f}", nullable=True)
        elif f == "mode":
            continue
        else:
            _str(v[f], f"{where}.{f}", nullable=(f in ("source_raw", "response_sha256")), limit=400)


def validate_memory(doc) -> None:
    _top(doc, ("boards", "postings"))
    if not isinstance(doc["boards"], dict) or not isinstance(doc["postings"], dict):
        raise ValueError("boards and postings must be objects")
    for bk, b in doc["boards"].items():
        _exact(b, ("last_complete",), f"boards[{bk}]")
        _obs_ref(b["last_complete"], f"boards[{bk}].last_complete", keys=OBS)
    for key, p in doc["postings"].items():
        _exact(p, POSTING, f"postings[{key!r}]")
        if p["key"] != key or key != f"greenhouse/{p['board']}/{p['id']}":
            raise ValueError(f"postings[{key!r}]: key must be greenhouse/<board>/<id>")
        if p["status"] not in POSTING_STATUS:
            raise ValueError(f"postings[{key!r}].status must be one of {POSTING_STATUS}")
        _str(p["title"], f"postings[{key!r}].title", nullable=True)
        _str(p["source_note"], f"postings[{key!r}].source_note")
        _obs_ref(p["first_observed"], f"postings[{key!r}].first_observed", nullable=False)
        for f in ("last_observed", "not_observed_since"):
            _obs_ref(p[f], f"postings[{key!r}].{f}")
        for f in ("verified_live_at", "verified_absent_at"):
            _obs_ref(p[f], f"postings[{key!r}].{f}", keys=CHECK)


def empty(namespace: str) -> dict:
    return {"schema_version": 1, "revision": 0, "namespace": namespace, "boards": {}, "postings": {}}
