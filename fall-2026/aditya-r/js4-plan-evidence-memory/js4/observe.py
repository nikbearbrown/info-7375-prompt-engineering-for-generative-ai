"""One capture -> one board observation (PLAN E10, Δ2).

Validation is the inherited JS2 parser's (ids, duplicates, meta.total). Completeness:
- Greenhouse with meta.total == len(jobs)  -> "verified" (note: the count comes from the same response;
  it catches a self-inconsistent response, not a server that truncates consistently);
- Greenhouse with no meta.total             -> "unverifiable";
- Greenhouse with meta.total != len(jobs)   -> "inconsistent" (positives only);
- Ashby                                     -> "unverifiable" (the response carries no count), or
  "suspect_incomplete" below the sanity floor (PLAN §6 budgets);
- 4xx/5xx, invalid JSON/schema, empty jobs  -> "unavailable" (nothing is observed).
"""
import json

from inherited.board import BoardError, BoardInconsistentError
from inherited.providers import PROVIDERS, SuspectEmpty

GH_FACTS = (("title", "title"), ("location", "location/name"), ("first_published", "first_published"),
            ("updated_at", "updated_at"), ("absolute_url", "absolute_url"))
AB_FACTS = (("title", "title"), ("location", "location"), ("secondaryLocations", "secondaryLocations"),
            ("isRemote", "isRemote"), ("workplaceType", "workplaceType"), ("publishedAt", "publishedAt"),
            ("jobUrl", "jobUrl"))


def include_job(job):
    """Seam for planted wrong version M7. Which jobs are observed never depends on posting text."""
    return True


def observe(cap, previous_ashby_count=None, floor=0.8):
    m = cap["meta"]
    provider = m["provider"]
    out = {"board": f"{provider}:{m['board']}", "provider": provider, "status": m["status"], "jobs": {},
           "n_jobs": 0}
    if m["status"] != 200:
        return {**out, "completeness": "unavailable", "basis": f"HTTP {m['status']}: I cannot tell what is on this board"}
    try:
        data = json.loads(cap["body"].decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as e:
        return {**out, "completeness": "unavailable", "basis": f"invalid JSON: {e}"}
    try:
        PROVIDERS[provider].parse(cap["body"])  # inherited validation
        n = len(data["jobs"])
        if provider == "greenhouse":
            meta = data.get("meta") or {}
            if "total" in meta:
                completeness, basis = "verified", f"meta.total {meta['total']} = len(jobs) {n}"
            else:
                completeness, basis = "unverifiable", "no meta.total in the response"
        elif previous_ashby_count and n < floor * previous_ashby_count:
            completeness = "suspect_incomplete"
            basis = f"len(jobs) {n} < {floor:.0%} of the previous Ashby capture ({previous_ashby_count})"
        else:
            completeness, basis = "unverifiable", "Ashby response carries no count; completeness cannot be verified"
    except BoardInconsistentError as e:
        completeness, basis = "inconsistent", str(e)
    except SuspectEmpty as e:
        return {**out, "completeness": "unavailable", "basis": str(e)}
    except BoardError as e:
        return {**out, "completeness": "unavailable", "basis": str(e)}
    jobs = {str(j["id"]): (i, j) for i, j in enumerate(data["jobs"]) if include_job(j)}
    return {**out, "completeness": completeness, "basis": basis, "jobs": jobs, "n_jobs": len(data["jobs"])}


def facts_for(provider, job, index, cap_sha):
    """Fields remembered for a posting, each with its source: [capture body sha256, JSON pointer]."""
    out = {}
    for name, path in (GH_FACTS if provider == "greenhouse" else AB_FACTS):
        v = job
        for part in path.split("/"):
            if not isinstance(v, dict) or part not in v:
                v = None
                break
            v = v[part]
        if v is not None or path in job:
            out[name] = {"v": v, "src": [cap_sha, f"/jobs/{index}/{path}"]}
    return out
