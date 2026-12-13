"""S4: check every claim against the saved raw bytes, the baseline snapshot, or a separate per-job request.

Results: supported / contradicted / insufficient / observed-only. A failed check never turns into a pass.
Imports only rawread (the checker's own reader) and the coordinator; never greenhouse.py or compare.py.
"""
from __future__ import annotations

import json
from pathlib import Path

from . import rawread
from .canon import bytes_hash, utc_now
from .config import job_url


def _result(claim, result, evidence, catches, residual):
    return {"claim_id": claim["claim_id"], "kind": claim["kind"], "posting_key": claim["posting_key"],
            "result": result, "evidence": evidence, "catches": catches, "residual": residual}


def check_claim(claim: dict, run_dir: Path, baseline: dict) -> dict:
    raw = rawread.raw_bytes(run_dir, claim["source"]["raw"])
    if bytes_hash(raw) != claim["source"]["sha256"]:
        return _result(claim, "contradicted", {"why": "raw bytes changed since the claim was made"}, "", "")
    jobs = rawread.jobs_by_id(raw)
    k, v = claim["kind"], claim["value"]
    if k == "count":
        board = claim["claim_id"][len("count-"):]
        ids = {f"greenhouse/{board}/{i}" for i in jobs}
        remembered = {key for key, p in baseline["postings"].items() if p["board"] == board}
        gone = {key for key in remembered - ids if baseline["postings"][key]["status"] != "verified-not-listed"}
        truth = {"observed": len(ids), "new": len(ids - remembered), "still_listed": len(ids & remembered),
                 "not_observed": len(gone)}
        return _result(claim, "supported" if truth == v else "contradicted", {"recomputed": truth},
                       "a wrong count or set difference in the producer", "both read the same list response")
    job = jobs.get(claim["posting_key"].rsplit("/", 1)[1])
    if job is None:
        return _result(claim, "contradicted", {"why": "posting id not in the raw response"}, "", "")
    if k == "new":
        remembered = claim["posting_key"] in baseline["postings"]
        ok = v["new_vs_memory"] == (not remembered) and v["memory_revision"] == baseline["revision"]
        return _result(claim, "supported" if ok else "contradicted",
                       {"in_baseline": remembered, "baseline_revision": baseline["revision"]},
                       "a diff computed against the wrong memory or with unqualified ids",
                       "'new to my memory' is not 'newly published'; a posting first seen today may be old")
    if k == "location":
        raw_loc = (job.get("location") or {}).get("name")
        return _result(claim, "supported" if raw_loc == v["location_name"] else "contradicted",
                       {"raw_location_name": raw_loc}, "a normalizer that rewrites or drops the location",
                       "the employer's field itself may be wrong or incomplete (offices, description)")
    if k == "remote":
        raw_loc = (job.get("location") or {}).get("name") or ""
        truth = "remote" in raw_loc.lower()
        return _result(claim, "supported" if truth == v["remote_in_location_field"] else "contradicted",
                       {"raw_location_name": raw_loc}, "a remote flag invented or lost by the producer",
                       "remote wording in the description is not checked")
    text = rawread.text_of(job.get("content") or "")
    if k == "pay":
        amounts = rawread.comp_amounts(text)
        if not v["ranges"]:
            if amounts:
                return _result(claim, "insufficient", {"source_comp_amounts": sorted(amounts)},
                               "a pay range the producer missed", "needs human review of the source text")
            return _result(claim, "insufficient", {"source_comp_amounts": []}, "",
                           "no pay found is unknown pay, not a negative")
        claimed = {n for r in v["ranges"] for n in (r["min"], r["max"])}
        missing = sorted(claimed - amounts)
        return _result(claim, "contradicted" if missing else "supported",
                       {"source_comp_amounts": sorted(amounts), "claimed_not_in_source": missing,
                        "unit_known": all(r["unit"] for r in v["ranges"])},
                       "a number misread, rounded or swapped by the producer",
                       "the amounts exist in the text; which location or level each range is for is not checked")
    if k == "sponsorship":
        sq = rawread.squash(text)
        has_words = any(w in sq for w in ("sponsor", "visa", "work authoriz", "authorized to work", "immigration"))
        if not v["sentences"]:
            return _result(claim, "insufficient", {"checker_found_wording": has_words},
                           "wording the producer missed" if has_words else "",
                           "no wording is unknown, not 'no sponsorship'")
        missing = [s for s in v["sentences"] if rawread.squash(s) not in sq]
        return _result(claim, "contradicted" if missing else "supported",
                       {"sentences_not_in_source": missing},
                       "a quote the producer invented or altered",
                       "supported means the wording exists; what it means for Supriya is not checked (human review)")
    if k == "listed":
        return _result(claim, "observed-only", {"observed_in_list_utc": v["observed_in_list_utc"]}, "",
                       "not individually rechecked; a list response can lag")
    return _result(claim, "insufficient", {"why": f"no check for kind {k}"}, "", "")


REVIEW_LIMIT = 5  # APPROVAL.md A6: "I can realistically review five postings in one sitting."


def liveness_sample(claims: list, compared: dict, limit: int = None) -> list:
    """Ashwin's ruling F2: "Support up to five within the request budget and defer anything unchecked."
    Kept postings first, in the filter's score order (G4), then, for a usable board with no kept posting, its
    smallest available id (JS4's per-board sanity recheck). At most `limit` ids (the run passes
    min(REVIEW_LIMIT, the liveness budget)); kept postings left unchecked are deferred by the gate."""
    usable = {bk.split("/", 1)[1] for bk, b in compared["boards"].items() if b["usable"]}
    kept = sorted((d for d in compared.get("decisions", []) if d["decision"] == "KEEP"
                   and d["key"].split("/")[1] in usable), key=lambda d: (-(d["score"] or 0), d["key"]))
    picks = [(d["key"].split("/")[1], d["key"].rsplit("/", 1)[1]) for d in kept]
    for bk, b in compared["boards"].items():
        board = bk.split("/", 1)[1]
        if board not in usable or any(pb == board for pb, _ in picks):
            continue
        avail = sorted(int(p["id"]) for p in compared["postings"] if p["board"] == board)
        if avail:
            picks.append((board, str(avail[0])))
    return picks if limit is None else picks[:limit]


def per_job(coord, board: str, job_id: str, category: str) -> dict:
    """A separate request and a separate parse: does the source list this id right now?"""
    url = job_url(board, job_id)
    res = coord.get(url, category, f"job__greenhouse__{board}__{job_id}__{category}")
    original = getattr(coord, "source_times", {}).get(url) if res["outcome"] == "http" else None
    out = {"board": board, "id": job_id, "url": res["url"], "category": category, "outcome": res["outcome"],
           "checked_utc": original or utc_now(),
           "http_status": res.get("status"), "raw": res.get("raw"), "response_sha256": res.get("sha256"),
           "retried": res.get("retried")}
    if original:  # SEEDED replay (PLAN section 7): original response time above, replay execution time here
        out["replayed_utc"] = utc_now()
    if res["outcome"] != "http":
        out.update(result="insufficient", why=f"no response ({res.get('failure') or res.get('why')})")
    elif res["status"] == 200:
        try:
            body = json.loads((coord.run_dir / res["raw"]).read_bytes().decode("utf-8"))
            same = str(body.get("id")) == job_id
        except (UnicodeDecodeError, json.JSONDecodeError, AttributeError):
            same = False
        out.update(result="supported" if same else "insufficient",
                   why="listed by the source at this time" if same else "HTTP 200 but the id does not match")
    elif res["status"] == 404:
        out.update(result="contradicted", why="HTTP 404: no longer listed at this endpoint")
    else:
        out.update(result="insufficient", why=f"HTTP {res['status']} is not evidence either way")
    return out
