# Verify claims from saved raw fields, saved versions, and recorded rule results.

import json
import re
from pathlib import Path

from ..common.paths import Paths
from ..judges.verdict import RELEVANT
from ..judges.words import strip_html
from .capture import Capture, Requests
from .claims import BASELINE, Compared, board_records, claim
from .memory import Store

# Cents are allowed but not captured: the live 12-06 run showed Stripe writing
# "$193,149.00 - $285,600.00/yr" (posting 8421452), which the first version of this pattern
# missed, so a real range was reported as insufficient (PLAN.md "Changes after the plan was written").
DOLLARS = r"([0-9]{1,3}(?:,[0-9]{3})+|[0-9]+)(?:\.[0-9]{2})?"
PAY_RANGE = re.compile(rf"\$\s*{DOLLARS}\s*(?:[-–—]|\bto\b)\s*\$?\s*{DOLLARS}(?![0-9,])",
                       re.IGNORECASE)
REMOTE_WORD = re.compile(r"\bremote\b", re.IGNORECASE)


# Keep the reported claim and the evidence together for withheld results.
def result(row: dict, status: str, evidence: dict, reason: str = "", **extra) -> dict:
    return {**row, "status": status, "evidence": evidence, "reason": reason, **extra}


# The same equality check can expose a planted number or an adapter field error.
def matches(row: dict, expected, evidence: dict, reason: str) -> dict:
    return result(row, "supported" if row["value"] == expected else "contradicted",
                  {**evidence, "observed": expected}, reason)


# Read fields independently of the adapter, including each secondary location.
def locations(ats: str, raw: dict) -> tuple[str, dict]:
    if ats == "greenhouse":
        primary, offices = raw.get("location"), raw.get("offices") or []
        names = [(primary or {}).get("name")]
        names.extend(office.get("location") or office.get("name") for office in offices if isinstance(office, dict))
        fields = {"location": primary, "offices": offices}
    else:
        secondary = raw.get("secondaryLocations") or []
        names = []
        for entry in [raw, *secondary]:
            if isinstance(entry, dict):
                address = entry.get("address")
                postal = address.get("postalAddress") if isinstance(address, dict) else None
                country = postal.get("addressCountry") if isinstance(postal, dict) else None
                names.extend([entry.get("location"), country])
        fields = {"location": raw.get("location"), "address": raw.get("address"), "secondaryLocations": secondary}
    distinct = dict.fromkeys(name.strip() for name in names if isinstance(name, str) and name.strip())
    return "; ".join(distinct), fields


# Ashby conflicts and missing explicit remote evidence cannot prove a work mode.
def remote_check(row: dict, ats: str, raw: dict, location: str, evidence: dict) -> dict:
    if ats == "ashby":
        mode, flag = raw.get("workplaceType"), raw.get("isRemote")
        evidence = {**evidence, "quote": {"workplaceType": mode, "isRemote": flag}}
        if not isinstance(mode, str) or mode.casefold() not in {"remote", "hybrid", "onsite", "on-site"}:
            return result(row, "insufficient", evidence, "workplaceType has no recognized value")
        remote = mode.casefold() == "remote"
        if isinstance(flag, bool) and flag != remote:
            return result(row, "insufficient", evidence, "workplaceType and isRemote disagree")
        return matches(row, remote, evidence, "workplaceType defines remote")
    if REMOTE_WORD.search(location):
        return matches(row, True, {**evidence, "quote": location}, "remote wording in location or offices")
    return result(row, "insufficient", evidence, "location and offices have no explicit remote wording")


# A detail request is optional and must never use a URL supplied by a posting.
def detail(row: dict, present: bool, capture: Capture, requests: Requests,
           folder: Path, paths: Paths, evidence: dict) -> dict:
    if requests.budget.stops_request():
        return result(row, "not_run", evidence, "budget")
    job_id = int(row["key"].rsplit(":", 1)[1])
    url = f"https://boards-api.greenhouse.io/v1/boards/stripe/jobs/{job_id}"
    body, status, code, reason = requests.get(capture.board.name, url, 1)
    saved = requests.policy.check_write(folder / "detail" / f"stripe-{job_id}.json")
    saved.write_text(json.dumps({"url": url, "status": status, "body": body.decode("utf-8", errors="replace")}))
    returned_id = None
    if status == 200:
        try:
            payload = json.loads(body)
            if isinstance(payload, dict) and type(payload.get("id")) is int:
                returned_id = payload["id"]
        except (ValueError, UnicodeError):
            returned_id = None
    evidence = {**evidence, "detail": {"url": url, "status": status,
                "raw_file": paths.show(saved), "returned_id": returned_id}}
    if code == "105":
        return result(row, "insufficient", evidence, reason, code=code)
    if present and status == 200 and returned_id == job_id:
        return result(row, "supported", evidence, "listed at fetched_at; control returned the same ID")
    if not present and status == 404:
        return result(row, "contradicted", evidence, "absent from list and detail returned HTTP 404")
    if present:
        return result(row, "insufficient", evidence, "listed control detail did not return the same ID")
    return result(row, "insufficient", evidence, "absent from list; detail did not confirm absence")


# Text claims need a quote from the raw payload, independent of the rule verdict.
def posting_check(row: dict, raw: dict, ats: str, phrases: list[str], evidence: dict) -> dict:
    kind = row["kind"]
    location, fields = locations(ats, raw)
    if kind == "location":
        return matches(row, location, {**evidence, "fields": fields}, "direct location field read")
    if kind == "remote":
        return remote_check(row, ats, raw, location, {**evidence, "fields": fields})
    content = raw.get("content" if ats == "greenhouse" else "descriptionHtml") or ""
    text = " ".join(strip_html(content).split())
    if kind == "sponsorship":
        for phrase in phrases:
            hit = re.search(re.escape(phrase), text, re.IGNORECASE)
            if hit:
                return result(row, "contradicted", {**evidence, "quote": hit.group()},
                              "independent work-eligibility phrase found")
        return result(row, "insufficient", evidence, "silence does not establish sponsorship")
    ranges = list(PAY_RANGE.finditer(text))
    if not ranges:
        return result(row, "insufficient", evidence, "no dollar range in raw posting text")
    quotes = [match.group() for match in ranges]
    amounts = [int(amount.replace(",", "")) for match in ranges for amount in match.groups()]
    return matches(row, [min(amounts), max(amounts)], {**evidence, "quote": quotes}, "raw dollar ranges")


# Each primary claim gets one check. Source inconsistencies get independent rows.
def verify(capture: Capture, compared: Compared, store: Store, version: int, phrases: list[str],
           requests: Requests, folder: Path, paths: Paths) -> list[dict]:
    name, ats = capture.board.name, capture.board.ats
    raw = capture.jobs(requests.policy)
    jobs = {f"{ats}:{name}:{job['id']}": job for job in reversed(raw["jobs"])}
    saved = store.read("seen", version)
    prior = board_records(saved["records"], ats, name)
    baseline = name not in saved["captures"]
    missing = set(board_records(prior, ats, name, listed=True)) - jobs.keys()
    rows = requests.trace.rows
    fetched = next(row["fetched"] for row in rows if row["event"] == "fetch" and row["board"] == name)
    kept = sum(row["verdict"]["verdict"] == RELEVANT for row in rows
               if row["event"] == "rule" and row["board"] == name)
    counts = {"fetched": len(raw["jobs"]), "new": BASELINE if baseline else len(jobs.keys() - prior.keys()),
              "missing": len(missing), "kept": kept}
    evidence = {**capture.source, "pre_seen_version": version, "pre_seen_file": f"versions/seen.v{version}.json"}
    claims_by_key = {row["key"]: row for row in compared.claims if row["kind"] == "still_live"}
    sampled = {}
    if capture.source["mode"] != "SEEDED":   # LIVE, or SIMULATED with an injected fetcher in tests
        for key in compared.sample:
            sampled[key] = detail(claims_by_key[key], key in jobs, capture, requests, folder, paths,
                                  {**evidence, "listed": key in jobs, "prior_source": prior.get(key, {}).get("source")})

    checked = []
    total = (raw.get("meta") or {}).get("total") if ats == "greenhouse" and isinstance(raw.get("meta"), dict) else None
    for row in compared.claims:
        key, kind = row["key"], row["kind"]
        if key is None:
            proof = {**evidence, "trace_fetched": fetched}
            if kind == "fetched" and type(total) is int:
                proof["meta_total"] = total
            checked.append(matches(row, counts[kind], proof, "raw recount and saved version or rule evidence"))
        elif kind == "still_live":
            if key in sampled:
                checked.append(sampled[key])
            elif capture.source["mode"] == "SEEDED":
                checked.append(result(row, "insufficient", {**evidence, "listed": key in jobs},
                                      "seed capture cannot establish current liveness"))
            else:
                checked.append(matches(row, key in jobs, evidence, "listed at fetched_at"))
        elif kind == "new":
            checked.append(matches(row, BASELINE if baseline else key not in prior, evidence,
                                   "baseline" if baseline else "saved pre-write seen version"))
        else:
            checked.append(posting_check(row, jobs[key], ats, phrases, evidence))
    if fetched != counts["fetched"]:
        checked.append(matches(claim(name, "raw_trace_fetched", fetched), counts["fetched"],
                               evidence, "raw list length disagrees with fetch trace"))
    if type(total) is int and total != counts["fetched"]:
        checked.append(matches(claim(name, "meta_total", total), counts["fetched"],
                               evidence, "Greenhouse meta.total disagrees with list length"))
    for key, control in sampled.items():
        if key in jobs and control["status"] == "insufficient":
            checked.append(result(claim(name, "detail_control", True, key), "contradicted",
                                  control["evidence"], control["reason"]))
    return checked
