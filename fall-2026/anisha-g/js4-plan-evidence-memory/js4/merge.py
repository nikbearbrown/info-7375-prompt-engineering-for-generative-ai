"""The merge rule for remembered postings (PLAN v1.1 §10.4, §10.6).

An observation is {id, status, at, source, [title, board]}. Per posting, the observation with the newer source time
wins; at the same time, a direct-get beats a board-list. Only live/gone observations count (v1.3 §12.4). A posting with no observation is left exactly as it was
(failed/suspect boards and unchecked ids produce no observations). A posting listed again goes gone -> live."""
import copy

RANK = {"seeded-from-js3-collection": 0, "board-list": 1, "direct-get": 2}


def _newer(obs, rec):
    a, b = obs["at"], rec.get("status_at") or ""
    if a != b: return a > b
    return RANK.get(obs["source"]["kind"], 0) > RANK.get((rec.get("source") or {}).get("kind"), 0)


def merge(postings, observations):
    out = copy.deepcopy(postings)
    for o in observations:
        if o.get("status") not in ("live", "gone"): continue      # v1.3 §12.4: unknown (or anything else) changes nothing
        r = out.get(o["id"])
        if r is None:
            out[o["id"]] = {"title": o.get("title"), "board": o.get("board"), "first_seen": o["at"],
                            "last_seen": o["at"] if o["status"] == "live" else None,
                            "status": o["status"], "status_at": o["at"], "source": o["source"], "last_check": None}
            continue
        if o["source"]["kind"] == "direct-get":
            r["last_check"] = {"kind": "direct-get", "result": o["status"], "at": o["at"], "url": o["source"].get("url"),
                               "http": o["source"].get("http")}
        if _newer(o, r):
            r["status"], r["status_at"], r["source"] = o["status"], o["at"], o["source"]
            if o["status"] == "live": r["last_seen"] = max(r.get("last_seen") or "", o["at"])
            if o.get("title"): r["title"] = o["title"]
    return out
