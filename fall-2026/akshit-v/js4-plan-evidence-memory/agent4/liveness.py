"""S3: check liveness at each posting's own URL (PLAN.md section 1; review criticisms C2, C5).

Order: kept new postings first, then disappeared postings, oldest-remembered first. At most `cap`
requests and only while the clock allows; the rest are `unchecked`, never `live`.
Labels: live (200), gone (404), error (any other status or a timeout; recorded),
        absent_from_list (Ashby disappeared: no per-posting check exists),
        present_in_list (Ashby new: no per-posting check exists), unchecked (cap or clock reached).
Every request passes agent4.policy (allow-listed hosts, GET only), via the transport.
"""
import hashlib
import time
from datetime import datetime, timezone

URLS = {
    "greenhouse": "https://boards-api.greenhouse.io/v1/boards/{board}/jobs/{nid}",
    "lever": "https://api.lever.co/v0/postings/{board}/{nid}?mode=json",
}


def posting_url(pid: str):
    ats, board, nid = pid.split(":", 2)
    return URLS[ats].format(board=board, nid=nid) if ats in URLS else None


def check(new_kept: list, disappeared: list, entries: dict, transport, cap: int, deadline: float,
          clock=time.monotonic) -> dict:
    """Returns {posting id: {"label", "status", "url", "sha256", "at", "reason"}}."""
    order = list(new_kept) + sorted(disappeared, key=lambda p: (entries.get(p, {}).get("first_seen_run", ""), p))
    out, used = {}, 0
    for pid in order:
        url = posting_url(pid)
        at = datetime.now(timezone.utc).isoformat(timespec="seconds")
        if url is None:
            label = "present_in_list" if pid in new_kept else "absent_from_list"
            out[pid] = {"label": label, "status": None, "url": None, "sha256": None, "at": at,
                        "reason": "Ashby has no per-posting endpoint (401); only the board list says this"}
            continue
        if used >= cap or clock() >= deadline:
            out[pid] = {"label": "unchecked", "status": None, "url": url, "sha256": None, "at": at,
                        "reason": "request cap reached" if used >= cap else "clock reached"}
            continue
        used += 1
        r = transport.get(url, timeout=max(1.0, min(15.0, deadline - clock())))
        sha = hashlib.sha256(r.body).hexdigest() if r.body is not None else None
        if r.status == 200:
            label = "live"
        elif r.status == 404:
            label = "gone"
        else:
            label = "error"
        out[pid] = {"label": label, "status": r.status, "url": url, "sha256": sha, "at": at,
                    "reason": r.detail or ""}
    return out


def edge_test(given: list, result: dict, cap_or_clock_hit: bool) -> None:
    """The S3 -> S5 edge test (PLAN.md section 3)."""
    from agent4.diff import EdgeTestFailed
    if set(given) != set(result):
        raise EdgeTestFailed(f"S3 edge: labels for {len(result)} ids, {len(set(given))} given")
    for pid, r in result.items():
        if r["label"] == "live" and r["status"] != 200 or r["label"] == "gone" and r["status"] != 404:
            raise EdgeTestFailed(f"S3 edge: {pid} labeled {r['label']} with status {r['status']}")
    if any(r["label"] == "unchecked" for r in result.values()) and not cap_or_clock_hit:
        raise EdgeTestFailed("S3 edge: unchecked postings although neither cap nor clock was reached")
