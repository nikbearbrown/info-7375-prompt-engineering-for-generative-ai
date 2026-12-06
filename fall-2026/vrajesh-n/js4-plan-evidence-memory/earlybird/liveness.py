"""S5 liveness lookup: ask the posting's own endpoint whether a "missing" posting still exists (PLAN.md v2 sections 2, 4).

The listing says a posting is absent; memory says it was live. Neither is the source of truth for *now*. A direct lookup
is a second, different question to the source: 404 means gone, 200 means the listing was incomplete. Ashby has no public
per-posting endpoint, so its evidence is labelled weaker rather than invented.
"""
import re

LOOKUP_URLS = {"greenhouse": "https://boards-api.greenhouse.io/v1/boards/{name}/jobs/{id}",
               "lever": "https://api.lever.co/v0/postings/{name}/{id}"}
_SAFE_ID = re.compile(r"^[A-Za-z0-9_-]{1,64}$")   # ids come from posting data: never let one shape a URL or a path


def lookup_url(board, pid):
    template = LOOKUP_URLS.get(board["platform"])
    return template.format(name=board["name"], id=pid) if template else None


def choose(d, max_lookups, per_suspect=3, eligible=None):
    """Deterministic picks: suspect boards first (up to per_suspect each, they need a second opinion most), then the
    remaining missing postings round-robin across boards, until max_lookups."""
    keys = sorted(k for k in d if eligible is None or k in eligible)
    picks = []
    for k in keys:
        if d[k]["status"] == "suspect":
            picks += [(k, i) for i in sorted(d[k]["missing"])[:per_suspect]]
    rest = {k: sorted(d[k]["missing"]) for k in keys if d[k]["status"] != "suspect"}
    depth = 0
    while any(depth < len(v) for v in rest.values()):
        picks += [(k, v[depth]) for k, v in rest.items() if depth < len(v)]
        depth += 1
    return picks[:max_lookups]


def _http_code(error):
    m = re.fullmatch(r"HTTP (\d{3})", error or "")
    return int(m.group(1)) if m else None


def run(d, board_list, tools, budget, trace, cache=None, max_lookups=None):
    """One evidence row for EVERY missing posting, so nothing is silently skipped. Raises BudgetExhausted if the request
    budget runs out; callers treat that as a stop."""
    cache = cache if cache is not None else {}
    by_key = {b["key"]: b for b in board_list}
    eligible = {k for k in d if k in by_key and by_key[k]["platform"] in LOOKUP_URLS}
    room = budget.limits["lookups"] - budget.used["lookups"]
    cap = min(max_lookups if max_lookups is not None else room, room)
    picked = set(choose(d, cap, eligible=eligible))
    evidence = []
    for key in sorted(d):
        for pid in sorted(d[key]["missing"]):
            if (key, pid) in cache:
                evidence.append(cache[(key, pid)])
                continue
            row = {"board": key, "id": pid, "evidence": None, "http": None, "url": None, "source": None, "raw_path": None}
            board = by_key.get(key)
            if key not in eligible:
                row["evidence"] = "no-endpoint"
            elif (key, pid) not in picked:
                row["evidence"] = "budget-spent"
            elif not _SAFE_ID.match(pid):
                row["evidence"] = "lookup-error"
            else:
                url = lookup_url(board, pid)
                budget.spend_lookup(f"{key} {pid}")
                obs = tools.fetch(key, url, f"lookups/{board['platform']}_{board['name']}_{pid}.json")
                row["url"], row["raw_path"] = url, obs.get("raw_path")
                if obs["status"] == "ok":
                    row.update(evidence="lookup-200", http=200, source=f"lookup:{url} HTTP 200")
                elif _http_code(obs.get("error")) == 404:
                    row.update(evidence="lookup-404", http=404, source=f"lookup:{url} HTTP 404")
                else:
                    row.update(evidence="lookup-error", http=_http_code(obs.get("error")))
            trace.record(key, "lookup", id=pid, evidence=row["evidence"], http=row["http"], source=row["source"],
                         raw_path=row["raw_path"])
            cache[(key, pid)] = row
            evidence.append(row)
    return evidence
