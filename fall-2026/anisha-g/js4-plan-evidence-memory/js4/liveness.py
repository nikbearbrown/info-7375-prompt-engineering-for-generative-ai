"""S5: the liveness check by direct GET of one posting (PLAN v1.1 §10.1, §10.6).
Only a 404, or a 200 whose id is a different posting, makes a posting gone. Redirects, other codes, non-JSON bodies
and network errors are 'unknown'. The budget is shared round-robin across boards, oldest last_seen first."""
import json
from datetime import datetime
from js4.policy import Blocked
from js4.diff import board_of

TEMPLATES = {"greenhouse": "https://boards-api.greenhouse.io/v1/boards/{slug}/jobs/{id}",
             "lever": "https://api.lever.co/v0/postings/{slug}/{id}"}


def posting_url(pid):
    ats, slug, jid = pid.split(":", 2)
    return TEMPLATES[ats].format(slug=slug, id=jid)


def preflight(policy, sample_ids):
    """S1b: the policy must allow one per-posting URL for every board family in the sample."""
    for pid in sample_ids:
        try: policy.check_request("GET", posting_url(pid))
        except Blocked as e: return False, f"{pid}: {e}"
    return True, "ok"


def classify(pid, resp):
    if isinstance(resp, Exception): return "unknown", f"error: {resp}"
    if resp.status == 404: return "gone", "HTTP 404"
    if resp.status != 200: return "unknown", f"HTTP {resp.status}"
    try: body = json.loads(resp.body)
    except ValueError: return "unknown", "HTTP 200 but not JSON"
    got = str(body.get("id")) if isinstance(body, dict) else None
    want = pid.split(":", 2)[2]
    if got is None: return "unknown", "HTTP 200 without an id"
    if got != want: return "gone", f"HTTP 200 for a different id ({got})"
    return "live", "HTTP 200, same id"


def select(remembered, candidate_ids, budget):
    """Missing ids whose status is live or unknown; round-robin across boards; oldest last_seen first in each board."""
    per = {}
    for pid in candidate_ids:
        r = remembered.get(pid) or {}
        if r.get("status") in ("live", "unknown"): per.setdefault(board_of(pid), []).append(pid)
    for b in per: per[b].sort(key=lambda p: ((remembered[p].get("last_seen") or ""), p))
    out, i = [], 0
    while len(out) < budget and any(per.values()):
        for b in sorted(per):
            if per[b] and len(out) < budget: out.append(per[b].pop(0))
        i += 1
    return out


def check_all(ids, fetch, timeout):
    res = []
    for pid in ids:
        url = posting_url(pid); at = datetime.now().astimezone().isoformat(timespec="seconds")
        try: r = fetch(url, timeout); http = r.status
        except Exception as e: r = e; http = None
        result, detail = classify(pid, r)
        res.append({"id": pid, "url": url, "http": http, "result": result, "detail": detail, "at": at})
    return res


def split_unchecked(remembered, missing_ids, picked):
    """Day-3 regression: missing ids not checked are either already gone in memory (S5 never re-checks them) or
    left out because of the budget. Only the second kind is 'unchecked (budget)'."""
    picked = set(picked); out = {"already_gone": [], "unchecked_budget": []}
    for pid in missing_ids:
        if pid in picked: continue
        out["already_gone" if (remembered.get(pid) or {}).get("status") == "gone" else "unchecked_budget"].append(pid)
    return out
