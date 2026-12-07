"""S4 and S7: the checks of EVIDENCE.md §1. Each one goes back to the SOURCE (the raw body, the version file on disk,
or a fresh per-posting request). None re-runs the generator on its own output.

Verdict: {"check", "board", "id", "claim", "verdict": "pass"|"fail"|"not run", "found", "reason"}.
C-LIVE needs the network; it lives in worker.py and returns the same shape.
"""

import gzip
import json
import re

from .text import plain_text


def verdict(check, claim, v, found=None, reason=None):
    return {"check": check, "board": claim["board"], "id": claim["id"], "claim": claim["claim"], "verdict": v,
            "found": found, "reason": reason}


def raw_index(raw_bytes):
    """id -> raw job dict, straight from the saved body (not through ats.py's parser)."""
    obj = json.loads(gzip.decompress(raw_bytes) if raw_bytes[:2] == b"\x1f\x8b" else raw_bytes)
    return {str(j["id"]): j for j in obj["jobs"]}


def raw_text(job, system):
    if system == "greenhouse":
        return plain_text(job.get("content") or "")
    return plain_text(job.get("descriptionHtml") or job.get("descriptionPlain") or "")


def c_quote(claim, raw_jobs, system):
    """The quote must appear verbatim in plain text recomputed from the raw body. Catches made-up/edited quotes."""
    q = claim.get("quote")
    if not q:
        return verdict("C-QUOTE", claim, "not run", reason="claim has no quote (silent / cannot tell)")
    job = raw_jobs.get(claim["id"])
    if job is None:
        return verdict("C-QUOTE", claim, "fail", reason="posting id not in the raw body")
    ok = q in raw_text(job, system)
    return verdict("C-QUOTE", claim, "pass" if ok else "fail", found=None if ok else "quote not in source text")


_NUM = re.compile(r"(\d[\d,]*(?:\.\d+)?)\s*([kK])?")


def _numbers_in(q):
    out = []
    for m in _NUM.finditer(q):
        v = float(m.group(1).replace(",", ""))
        out.append(int(v * 1000) if m.group(2) else int(v))
    return out


def c_pay(claim, raw_jobs, system):
    v = claim["value"]
    if v == "cannot tell":
        return verdict("C-PAY", claim, "not run", reason="no pay stated")
    job = raw_jobs.get(claim["id"])
    if job is None:
        return verdict("C-PAY", claim, "fail", reason="posting id not in the raw body")
    if v["min"] is not None and v["max"] is not None and v["min"] > v["max"]:
        return verdict("C-PAY", claim, "fail", found=f"min {v['min']} > max {v['max']}")
    if claim["source"]["field"].startswith("field:"):
        comps = (job.get("compensation") or {}).get("summaryComponents") or []
        pairs = [(c.get("minValue"), c.get("maxValue")) for c in comps]
        ok = (v["min"], v["max"]) in pairs
        return verdict("C-PAY", claim, "pass" if ok else "fail", found=None if ok else f"source pairs {pairs}")
    q = claim.get("quote") or ""
    if q not in raw_text(job, system):
        return verdict("C-PAY", claim, "fail", found="pay quote not in source text")
    nums = _numbers_in(q)
    ok = v["min"] in nums and v["max"] in nums
    return verdict("C-PAY", claim, "pass" if ok else "fail", found=None if ok else f"numbers in source quote {nums}")


def c_loc(claim, raw_jobs, system, location_state):
    """Recompute the location state from the raw JSON fields. Shares the rule (location_state) with the generator:
    EVIDENCE.md says so; this catches parser/field errors, not rule blind spots."""
    job = raw_jobs.get(claim["id"])
    if job is None:
        return verdict("C-LOC", claim, "fail", reason="posting id not in the raw body")
    if system == "greenhouse":
        loc, rf = (job.get("location") or {}).get("name") or "", None
    else:
        places = [job.get("location") or ""] + [s.get("location") or "" for s in job.get("secondaryLocations") or []]
        loc = "; ".join(p for p in places if p)
        rf = {"isRemote": job.get("isRemote"), "workplaceType": job.get("workplaceType")}
    got = location_state(loc, rf)
    return verdict("C-LOC", claim, "pass" if got == claim["value"] else "fail",
                   found=None if got == claim["value"] else f"raw fields give {got!r} from {loc!r}")


def c_new(claim, version_doc):
    """version_doc = memory v{mem_v_read} as loaded from disk with its sha256 verified (vstore.load_version)."""
    board = version_doc.get("boards", {}).get(claim["board"])
    if board is None:
        want = "first_observed"
        ok = claim["value"] == want
    else:
        in_mem = claim["id"] in board["postings"]
        ok = (claim["value"] == "seen") == in_mem and claim["value"] != "first_observed"
    return verdict("C-NEW", claim, "pass" if ok else "fail",
                   found=None if ok else f"v{version_doc['version']} on disk disagrees with claim {claim['value']!r}")
