"""S6: the shortlist (FILTER.md v1.1 from JS3, on Day 2) and the claims about each shortlisted job.

Claim kinds (PLAN.md section 5): live, new, location (with remote), sponsorship/authorization, pay. Every
claim carries a source pointer (board, body hash, position, id) and the evidence its kind requires.
"""

import re

from js3.filter import run_filter

SPONSOR = (r"(?i)\b(visas?|sponsor\w*|work authori[sz]ation|authori[sz]ed to work|security clearances?|"
           r"clearances?|citizenship|U\.S\. (?:citizens?|persons?)|green cards?|ITAR|export control\w*)\b")
PAY = re.compile(r"\$\s?(\d{1,3}(?:,\d{3})+|\d+)(\.\d+)?(?!,?\d)\s?([kK](?![A-Za-z]))?")


def amounts_in(quote):
    return [int(round(float(n.replace(",", "") + d) * (1000 if k else 1))) for n, d, k in PAY.findall(quote)]


def pay_quote(text):
    """The first dollar amount, and a second one if it follows within 40 characters (a range)."""
    found = list(PAY.finditer(text))
    if not found:
        return None
    first, end = found[0], found[0].end()
    if len(found) > 1 and found[1].start() - first.end() <= 40:
        end = found[1].end()
    return text[max(0, first.start() - 60):end].strip()


def sponsor_quote(text):
    match = re.search(SPONSOR, text)
    if not match:
        return None
    start = max(text.rfind(". ", 0, match.start()) + 2, match.start() - 150, 0)
    stop = text.find(".", match.end())
    stop = min(stop + 1 if stop != -1 else len(text), match.end() + 150)
    return text[start:stop].strip()


def location_claim(posting):
    raw, system = posting["raw"], posting["system"]
    if system == "greenhouse":
        loc = (raw.get("location") or {}).get("name")
        return {"location": loc, "remote": "remote" in (loc or "").lower()}, "jobs[%d].location.name" % posting["index"]
    if system == "lever":
        return ({"location": (raw.get("categories") or {}).get("location"),
                 "remote": (raw.get("workplaceType") or "").lower() == "remote"},
                "[%d].categories.location; remote from [%d].workplaceType" % (posting["index"], posting["index"]))
    return ({"location": raw.get("location"), "remote": bool(raw.get("isRemote"))},
            "jobs[%d].location; remote from jobs[%d].isRemote" % (posting["index"], posting["index"]))


def make_shortlist(day2, resume):
    postings = [p for view in day2.values() for p in view["postings"]]
    results, shortlist = run_filter(postings, resume)
    entries = []
    for item in shortlist:
        p, r = item["posting"], item["result"]
        entries.append({"job": p["key"], "board": p["board"], "id": p["id"], "index": p["index"],
                        "title": p["title"], "location": p["location"]["name"], "ids": item["ids"],
                        "filter": "FILTER.md v1.1 (JS3)", "score": r["score"], "outcome": r["outcome"],
                        "failed": r["failed"], "skills": r["skills"], "text_sha256": p["text_sha256"],
                        "body_sha256": day2[p["board"]]["body_sha256"]})
    return entries, {p["key"]: p for p in postings}, sum(1 for r in results.values() if r["outcome"] == "keep")


def make_claims(entry, posting, day1_view):
    pointer = {"board": entry["board"], "day": "day2", "body_sha256": entry["body_sha256"],
               "index": posting["index"], "id": posting["id"]}
    text = posting["text"]

    def claim(kind, value, **evidence):
        return {"claim_id": "%s:%s" % (entry["job"], kind), "job": entry["job"], "kind": kind, "value": value,
                "source": pointer, "evidence": evidence, "made_by": "S6 (js4/claims.py)"}

    out = [claim("live", True, id_field="decoded top-level id at position %d" % posting["index"])]
    if day1_view is None or not day1_view["usable"]:
        out.append(claim("new", None, why="no usable Day 1 body for this board"))
    else:
        out.append(claim("new", posting["id"] not in set(day1_view["unique_ids"]),
                         day1_body_sha256=day1_view["body_sha256"], day1_unique_ids=len(day1_view["unique_ids"])))
    value, path = location_claim(posting)
    out.append(claim("location", value, path=path))
    quote = sponsor_quote(text)
    if quote:
        out.append(claim("sponsorship", "stated", quote=quote))
    else:
        out.append(claim("sponsorship", "not stated", pattern=SPONSOR, searched="posting text (section 2)",
                         text_sha256=posting["text_sha256"]))
    quote = pay_quote(text)
    if quote:
        out.append(claim("pay", {"amounts": amounts_in(quote)}, quote=quote))
    else:
        out.append(claim("pay", "not stated", searched="posting text (section 2)", pattern=PAY.pattern,
                         text_sha256=posting["text_sha256"]))
    return out
