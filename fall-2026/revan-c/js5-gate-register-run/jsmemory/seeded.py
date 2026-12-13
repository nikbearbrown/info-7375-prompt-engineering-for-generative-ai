"""PLAN.md §11a: the seeded day-1 input check that can actually run.

The SHA-256 values were computed on 2026-11-28; the JS2 trace of 2026-11-10 records only path and byte count.
"""
import hashlib
import json

from .policy import JS2_TRACE

SEEDED = (
    ("klaviyo", "greenhouse", "evidence/js2/2026-11-10T06-33-08Z_klaviyo.body",
     "d92c86bc074ee6d096f6afe49c7ad4eddca51fe2766fcd855adca086b1b02067"),
    ("duolingo", "greenhouse", "evidence/js2/2026-11-10T06-33-08Z_duolingo.body",
     "2d26e9d9e8686415ab8f51ecac4302eb273d6c170a13548a972ff50bb74932c7"),
    ("patchmypc", "lever", "evidence/js2/2026-11-10T06-33-08Z_patchmypc.body",
     "4baa68428e69fc3b10cfb9fa4aed433b4cca10f3b4cefd80a92f5c9d958230cf"),
)


def verify(ws):
    """One result per seeded board: ok only if the JS2 trace names the file as an ok 200 response,
    its byte count matches the trace, and its SHA-256 matches the pinned value."""
    try:
        trace = json.loads(ws.read_bytes(JS2_TRACE))
    except (OSError, ValueError) as exc:
        return [{"board": b, "ats": ats, "path": p, "ok": False, "error": f"JS2 trace unreadable: {exc}",
                 "sha256": None, "raw_bytes": None, "raw": None, "observed_at": None}
                for b, ats, p, _sha in SEEDED]
    entries = {e.get("board"): e for e in trace.get("boards", [])}
    observed_at = trace.get("started_at")
    results = []
    for board, ats, path, pinned in SEEDED:
        r = {"board": board, "ats": ats, "path": path, "ok": False, "error": None, "sha256": None,
             "raw_bytes": None, "raw": None, "observed_at": observed_at}
        e = entries.get(board)
        try:
            raw = ws.read_bytes(path)
        except OSError as exc:
            r["error"] = f"seeded body unreadable: {exc}"
            results.append(r)
            continue
        r.update(raw=raw, raw_bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest())
        if e is None or e.get("outcome") != "ok" or e.get("http_status") != 200:
            r["error"] = "JS2 trace does not record this board as an ok 200 response"
        elif e.get("raw_path") != path:
            r["error"] = f"JS2 trace raw_path {e.get('raw_path')!r} differs from {path!r}"
        elif e.get("raw_bytes") != len(raw):
            r["error"] = f"raw_bytes: JS2 trace says {e.get('raw_bytes')}, file has {len(raw)}"
        elif r["sha256"] != pinned:
            r["error"] = f"sha256 {r['sha256']} differs from the PLAN.md pin {pinned}"
        else:
            r["ok"] = True
        results.append(r)
    return results
