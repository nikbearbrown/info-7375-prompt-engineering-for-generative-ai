"""APPROVAL.md A9: is each approved posting still what was approved, at the time of use? (new in JS5)

This is the check that should fail differently from the proposal. The proposal was built from the
board LIST endpoints through js5/boards.py's parsers (and, for Ashby, liveness = presence in that
same list, JS4's weak spot). This module never imports boards.py. It fetches one URL per posting:

- Greenhouse: the per-job API endpoint, read with plain json: live = HTTP 200 and the body's id is
  this posting; then title, location.name and sha256(content) are compared with the proposal.
- Ashby: the public job page on jobs.ashbyhq.com (a different host from api.ashbyhq.com, the page a
  person would open), reading the posting object embedded in the page: live = HTTP 200, a posting
  object, its id is this posting, isListed true; then title, locationName and sha256(descriptionHtml).

fresh(items, fetch, timeout, budget) -> {uid: record}. Every uid gets exactly one record; a failed or
unbudgeted GET is `unknown`, never `live`.
"""
import hashlib
import json
import re

from js5.common import iso, utcnow

_APPDATA = re.compile(r"window\.__appData\s*=\s*(\{.*?\});\s*\n", re.S)


def url_for(item):
    system, board, pid = item["uid"].split(":", 2)
    if system == "greenhouse":
        return f"https://boards-api.greenhouse.io/v1/boards/{board}/jobs/{pid}"
    if system == "ashby":
        return f"https://jobs.ashbyhq.com/{board}/{pid}"
    raise ValueError(system)


def _sha(s):
    return hashlib.sha256((s or "").encode("utf-8")).hexdigest()


def read_greenhouse(body, pid):
    d = json.loads(body)
    if str(d.get("id")) != pid:
        return None, f"body id {d.get('id')!r} is not {pid!r}"
    return {"title": d.get("title"), "location": (d.get("location") or {}).get("name"),
            "text_sha256": _sha(d.get("content"))}, None


def read_ashby_page(body, pid):
    m = _APPDATA.search(body.decode("utf-8", "replace"))
    if not m:
        return None, "no posting data in the page"
    p = json.loads(m.group(1)).get("posting")
    if not p:
        return None, "page has no posting (posting: null)"
    if str(p.get("id")) != pid:
        return None, f"page posting id {p.get('id')!r} is not {pid!r}"
    if p.get("isListed") is False:
        return None, "posting is unlisted"
    return {"title": p.get("title"), "location": p.get("locationName"),
            "text_sha256": _sha(p.get("descriptionHtml"))}, None


def fresh(items, fetch, timeout, budget):
    out = {}
    for it in items:
        uid = it["uid"]
        system, _, pid = uid.split(":", 2)
        url = url_for(it)
        rec = {"uid": uid, "url": url, "checked_utc": iso(utcnow()), "check": f"A9 fresh GET ({system})"}
        if budget["gets"] <= 0:
            out[uid] = dict(rec, status="unknown", why="fresh-check GET budget used up")
            continue
        budget["gets"] -= 1
        res = fetch(url, timeout)
        rec["http_status"] = res.status
        if res.status == 404:
            out[uid] = dict(rec, status="gone", why="HTTP 404")
            continue
        if res.status != 200:
            out[uid] = dict(rec, status="unknown", why=res.error or f"HTTP {res.status}")
            continue
        try:
            seen, why = (read_greenhouse if system == "greenhouse" else read_ashby_page)(res.body, pid)
        except (ValueError, AttributeError) as e:
            seen, why = None, f"unreadable body: {e}"
        if seen is None:
            out[uid] = dict(rec, status="gone" if "posting: null" in (why or "") or "unlisted" in (why or "") else "unknown",
                            why=why)
            continue
        changed = [k for k in ("title", "location") if (seen[k] or "") != (it.get(k) or "")]
        text_compared = bool(it.get("text_sha256"))
        if text_compared and seen["text_sha256"] != it["text_sha256"]:
            changed.append("text")
        out[uid] = dict(rec, status="live", seen=seen, changed=changed, text_compared=text_compared)
    return out


def a9_failures(fresh_records, items):
    """The A9 verdict: every item live and unchanged. Returns {uid: reason} for the ones that are not."""
    bad = {}
    for it in items:
        r = fresh_records.get(it["uid"])
        if r is None:
            bad[it["uid"]] = "no fresh record"
        elif r["status"] != "live":
            bad[it["uid"]] = f"{r['status']}: {r.get('why')}"
        elif r.get("changed"):
            bad[it["uid"]] = f"changed at the source: {r['changed']}"
    return bad
