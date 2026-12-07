"""The JS4 listing gate (PLAN.md v0.2 section 3, "Testable listing gate").

A listing is one of:

- "failed":    not HTTP 200, not the provider's JSON object with a `jobs` array, or a job
               without a valid provider ID. Nothing in it is used.
- "anomalous": parseable, but with a conflicting duplicate, a missing/invalid/mismatched
               Greenhouse `meta.total`, zero unique IDs, or fewer unique IDs than 80% of the
               board's most recent accepted listing count.
- "accepted":  none of the above. Passing does NOT prove the feed is complete.

Duplicates: two records with the same ID are an exact duplicate when their parsed JSON values
are identical (compared as canonical JSON with sorted object keys, so a missing field differs
from null, array order matters, and 1 differs from 1.0 and from true). Exact duplicates are
removed and counted. Any difference, in a named field or any other, is a conflict; the
records are never silently merged and the listing is anomalous.

The count rule is integer arithmetic: anomalous when unique * 5 < baseline * 4. For a
baseline of 777, 621 is anomalous and 622 passes (622 > 621.6).
"""

import json
from dataclasses import dataclass, field

from . import providers
from .js4limits import ANOMALY_DENOMINATOR, ANOMALY_NUMERATOR

ACCEPTED, ANOMALOUS, FAILED = "accepted", "anomalous", "failed"

# The fields PLAN section 3 names for the conflict comparison. JS4 memory stores exactly
# these raw values as posting facts, so "changed posting fields" uses the same set.
COMPARED_FIELDS = {
    "greenhouse": ("title", "location", "absolute_url", "offices"),
    "ashby": ("title", "location", "secondaryLocations", "address", "isRemote",
              "workplaceType", "jobUrl", "applyUrl"),
}


def canonical(value) -> str:
    return json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(",", ":"))


@dataclass
class GateResult:
    provider: str
    outcome: str
    reasons: list = field(default_factory=list)
    unique_ids: tuple = ()
    jobs_in_response: int | None = None
    exact_duplicates_removed: int = 0
    conflicting_ids: list = field(default_factory=list)
    conflict_fields: dict = field(default_factory=dict)   # id -> differing named fields
    declared_total: object = None                         # Greenhouse meta.total as found
    total_check: str = "not applicable"
    baseline_count: int | None = None
    records: dict = field(default_factory=dict)           # id -> first record (non-conflicting IDs)

    @property
    def parsed(self) -> bool:
        return self.outcome != FAILED

    def as_dict(self) -> dict:
        return {
            "outcome": self.outcome,
            "reasons": self.reasons,
            "unique_ids": len(self.unique_ids) if self.parsed else None,
            "jobs_in_response": self.jobs_in_response,
            "exact_duplicates_removed": self.exact_duplicates_removed if self.parsed else None,
            "conflicting_ids": self.conflicting_ids,
            "conflict_fields": {str(k): v for k, v in self.conflict_fields.items()},
            "declared_total": self.declared_total,
            "total_check": self.total_check,
            "baseline_count": self.baseline_count,
        }


def threshold_breached(unique: int, baseline: int | None) -> bool:
    if baseline is None:
        return False
    return unique * ANOMALY_DENOMINATOR < baseline * ANOMALY_NUMERATOR


def check_listing(provider: str, status: int | None, body: bytes | None, baseline: int | None) -> GateResult:
    result = GateResult(provider=provider, outcome=FAILED, baseline_count=baseline)
    if provider not in COMPARED_FIELDS:
        result.reasons.append(f"unknown provider {provider!r}")
        return result
    if status != 200:
        result.reasons.append(f"HTTP status {status!r}, not 200")
        return result
    if not body:
        result.reasons.append("empty body")
        return result
    try:
        data = json.loads(body)
    except (UnicodeDecodeError, json.JSONDecodeError) as err:
        result.reasons.append(f"not valid JSON: {err}")
        return result
    if not isinstance(data, dict):
        result.reasons.append(f"top level is {type(data).__name__}, not an object")
        return result
    jobs = data.get("jobs")
    if not isinstance(jobs, list):
        result.reasons.append("'jobs' is missing or not an array")
        return result
    for index, job in enumerate(jobs):
        if not isinstance(job, dict) or "id" not in job or not providers.valid_id(provider, job["id"]):
            result.reasons.append(f"job {index} has no valid {provider} ID")
            return result

    result.jobs_in_response = len(jobs)
    first, order, conflicts = {}, [], {}
    for job in jobs:
        pid = job["id"]
        if pid not in first:
            first[pid] = job
            order.append(pid)
            continue
        if canonical(job) == canonical(first[pid]):
            result.exact_duplicates_removed += 1
            continue
        differing = [f for f in COMPARED_FIELDS[provider]
                     if (f in job) != (f in first[pid]) or canonical(job.get(f)) != canonical(first[pid].get(f))]
        conflicts.setdefault(pid, set()).update(differing or ["(another field)"])
    result.unique_ids = tuple(order)
    result.conflicting_ids = sorted(conflicts, key=str)
    result.conflict_fields = {pid: sorted(conflicts[pid]) for pid in result.conflicting_ids}
    result.records = {pid: first[pid] for pid in order if pid not in conflicts}

    reasons = []
    if conflicts:
        reasons.append(f"{len(conflicts)} conflicting duplicate ID(s)")
    if provider == "greenhouse":
        meta = data.get("meta")
        total = meta.get("total") if isinstance(meta, dict) else None
        result.declared_total = total if isinstance(meta, dict) and "total" in meta else "missing"
        if not isinstance(meta, dict) or "total" not in meta:
            result.total_check = "missing"
            reasons.append("meta.total is missing")
        elif not isinstance(total, int) or isinstance(total, bool) or total < 0:
            result.total_check = "invalid"
            reasons.append(f"meta.total {total!r} is not a nonnegative integer")
        elif total != len(jobs):
            result.total_check = "mismatch"
            reasons.append(f"meta.total {total} != {len(jobs)} jobs in the array")
        else:
            result.total_check = "match"
    unique = len(order)
    if unique == 0:
        reasons.append("zero unique IDs")
    elif threshold_breached(unique, baseline):
        reasons.append(f"{unique} unique IDs is below 80% of the accepted baseline {baseline} "
                       f"({baseline * ANOMALY_NUMERATOR / ANOMALY_DENOMINATOR})")
    result.reasons = reasons
    result.outcome = ANOMALOUS if reasons else ACCEPTED
    return result


def posting_facts(provider: str, record: dict) -> dict:
    """The raw values of the compared fields that are present (a missing field stays missing)."""
    return {f: record[f] for f in COMPARED_FIELDS[provider] if f in record}
