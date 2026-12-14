"""The independent live check (PLAN.md section 10), run by release just before anything is written.

It shares no code with the agent: standard library only, nothing imported from agent, agent4 or agent5 (a test reads
this file's imports). It reads the proposal JSON and config/hosts.json, and makes fresh requests: no cache, no memory,
no saved run. Its independence is in time and in code, not in source: it asks the same boards the agent asked.

Per posting it answers:
  open       the board still shows the same posting, same title, same location
  closed     the posting's own URL answered 404 and the board list no longer has it (Ashby: gone from the list)
  changed    still there, but the title or location is not what was approved
  uncertain  a timeout, a network error, any other status, a 200 with another id, or the two routes disagree
Only "open" lets a release go ahead. "uncertain" blocks without claiming the job closed.

Greenhouse and Lever: route 1 is the posting's own URL, route 2 is a fresh board list. Ashby has no per-posting URL, so
it is checked by list only, and the result says "list_only": true.

usage: python3 -I independent/recheck_live.py proposals/<fp>.json [--keys k1,k2]
"""
import json
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
AGENT = "js5-independent-check/1.0 (course project; public job-board APIs only)"
POSTING = {
    "greenhouse": "https://boards-api.greenhouse.io/v1/boards/{board}/jobs/{id}",
    "lever": "https://api.lever.co/v0/postings/{board}/{id}",
}
COUNTRY_TAGS = {"US", "USA", "UNITED STATES", "CA", "CANADA", "GB", "UK", "SE", "DE", "FR", "IN", "BR", "JP", "SG", "AU"}
LISTING = {
    "greenhouse": "https://boards-api.greenhouse.io/v1/boards/{board}/jobs",
    "lever": "https://api.lever.co/v0/postings/{board}?mode=json",
    "ashby": "https://api.ashbyhq.com/posting-api/job-board/{board}",
}


def fetch(url, timeout=15):
    """(status, body bytes) or (error text, None). One attempt, no cache."""
    req = urllib.request.Request(url, headers={"User-Agent": AGENT, "Cache-Control": "no-cache"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status, r.read()
    except urllib.error.HTTPError as e:
        return e.code, None
    except Exception as e:  # timeout, DNS, TLS, reset: all uncertain
        return f"network error: {type(e).__name__}", None


def norm(text):
    return " ".join(str(text or "").split()).lower()


def places(location_text):
    """'Toronto; New York, NY (CA)' -> ['toronto', 'new york, ny']: the parts of a location, without a country tag."""
    text = str(location_text or "").rstrip()
    if text.endswith(")") and "(" in text:
        head, tail = text.rsplit("(", 1)
        if tail.rstrip(") ").upper() in COUNTRY_TAGS:
            text = head
    return [norm(p) for p in text.split(";") if norm(p)]


COUNTRY_SAME = {"US": "US", "USA": "US", "UNITED STATES": "US", "CA": "CA", "CANADA": "CA", "GB": "GB", "UK": "GB",
                "UNITED KINGDOM": "GB"}


def country_code(text):
    """'USA', 'United States', 'US' -> 'US'; '' or None -> None. Added after L2 (PLAN.md A8)."""
    t = " ".join(str(text or "").split()).upper()
    return COUNTRY_SAME.get(t, t) or None


def approved_country(location_text):
    """'New York, NY; Toronto (US)' -> 'US': the country tag the approved location carries, if any."""
    text = str(location_text or "").rstrip()
    if text.endswith(")") and "(" in text:
        tail = text.rsplit("(", 1)[1].rstrip(") ")
        if tail.upper() in COUNTRY_TAGS:
            return country_code(tail)
    return None


class Checker:
    def __init__(self, allowed_hosts, get=fetch):
        self.allowed = set(allowed_hosts)
        self.get = get
        self.lists = {}
        self.requests = 0

    def _get(self, url):
        host = urllib.parse.urlparse(url).hostname
        if host not in self.allowed:
            return f"host {host} is not on the allow-list (not fetched)", None
        self.requests += 1
        return self.get(url)

    def board_list(self, system, board):
        key = (system, board)
        if key not in self.lists:
            status, body = self._get(LISTING[system].format(board=board))
            jobs = None
            if status == 200 and body is not None:
                try:
                    data = json.loads(body)
                    items = data if system == "lever" else data.get("jobs", [])
                    jobs = {str(j.get("id")): j for j in items if not (system == "ashby" and j.get("isListed") is False)}
                except (ValueError, AttributeError):
                    status = "200 but not a readable list"
            self.lists[key] = (status, jobs)
        return self.lists[key]

    def compare(self, system, job, item):
        """Differences between what the board shows now and what was approved."""
        diffs = []
        title = job.get("text") if system == "lever" else job.get("title")
        if norm(title) != norm(item.get("title")):
            diffs.append(f"title now {title!r}, approved {item.get('title')!r}")
        if system == "greenhouse":
            now_loc = (job.get("location") or {}).get("name")
            if norm(now_loc) != norm(item.get("location")):
                diffs.append(f"location now {now_loc!r}, approved {item.get('location')!r}")
        else:
            if system == "lever":
                cats = job.get("categories") or {}
                shown = [cats.get("location")] + list(cats.get("allLocations") or [])
            else:
                shown = [job.get("location")] + [s.get("location") for s in job.get("secondaryLocations") or []]
            shown = {norm(s) for s in shown if s}
            missing = [p for p in places(item.get("location")) if p not in shown]
            if missing:
                diffs.append(f"location parts {missing} are no longer shown (now {sorted(shown)})")
            # added after L2 (PLAN.md A8): the country tag is not part of the places above, so compare it on its own
            if system == "lever":
                now_country = country_code(job.get("country"))
            else:
                now_country = country_code(((job.get("address") or {}).get("postalAddress") or {}).get("addressCountry"))
            was = approved_country(item.get("location"))
            if was and now_country and now_country != was:
                diffs.append(f"country now {now_country}, approved {was}")
        return diffs

    def one(self, item):
        system, board, job_id = item["key"].split(":", 2)
        out = {"key": item["key"], "list_only": system == "ashby", "routes": {}}
        lst_status, jobs = self.board_list(system, board)
        in_list = None if jobs is None else job_id in jobs
        out["routes"]["list"] = {"url": LISTING[system].format(board=board), "status": lst_status, "in_list": in_list}
        if system == "ashby":
            if jobs is None:
                return {**out, "outcome": "uncertain", "why": f"the board list gave no clear answer ({lst_status})"}
            if not in_list:
                return {**out, "outcome": "closed", "why": "no longer in the board list (list only)"}
            diffs = self.compare(system, jobs[job_id], item)
            return {**out, "outcome": "changed" if diffs else "open", "why": "; ".join(diffs) or "in the list, same title and location (list only)"}
        url = POSTING[system].format(board=board, id=job_id)
        status, body = self._get(url)
        out["routes"]["posting"] = {"url": url, "status": status}
        if status == 404:
            if in_list:
                return {**out, "outcome": "uncertain", "why": "the posting URL said 404 but the list still has it"}
            return {**out, "outcome": "closed", "why": f"the posting URL answered 404 and the list does not have it ({url})"}
        if status != 200 or body is None:
            return {**out, "outcome": "uncertain", "why": f"the posting URL gave no clear answer ({status})"}
        try:
            job = json.loads(body)
        except ValueError:
            return {**out, "outcome": "uncertain", "why": "the posting URL answered 200 but not with JSON"}
        if str(job.get("id")) != job_id:
            return {**out, "outcome": "uncertain", "why": f"the posting URL answered 200 with another id ({job.get('id')!r})"}
        if in_list is False:
            return {**out, "outcome": "uncertain", "why": "the posting URL answered 200 but the list no longer has it"}
        if in_list is None:
            return {**out, "outcome": "uncertain", "why": f"the list gave no clear answer ({lst_status}), so the two routes cannot agree"}
        diffs = self.compare(system, job, item)
        return {**out, "outcome": "changed" if diffs else "open", "why": "; ".join(diffs) or "answered 200, same id, same title and location, and in the list"}


def check(proposal, keys=None, get=fetch, allowed_hosts=None):
    if allowed_hosts is None:
        allowed_hosts = json.loads((ROOT / "config" / "hosts.json").read_text(encoding="utf-8"))["allowed_hosts"]
    c = Checker(allowed_hosts, get)
    started = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    results = {}
    for item in proposal.get("items", []):
        if keys is None or item["key"] in keys:
            results[item["key"]] = c.one(item)
    return {"checked_at": started, "requests": c.requests, "results": results,
            "all_open": bool(results) and all(r["outcome"] == "open" for r in results.values())}


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    if not argv:
        print(__doc__)
        return 2
    proposal = json.loads(Path(argv[0]).read_bytes())
    keys = None
    if "--keys" in argv:
        keys = set(argv[argv.index("--keys") + 1].split(","))
    print(json.dumps(check(proposal, keys), indent=1, sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())
