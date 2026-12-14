# Build claims from Compare and Filter so Check can challenge them against saved evidence.

import re
from dataclasses import dataclass

from ..judges.checks import Criteria
from ..judges.rule import judge
from ..judges.verdict import RELEVANT
from ..judges.words import salaries_in, strip_html
from ..loop.trace import Trace
from .capture import Capture

BASELINE = "n/a (baseline)"
REMOTE = re.compile(r"\bremote\b", re.IGNORECASE)


@dataclass
class Compared:
    """Keep the candidate and sample sets available to both the evidence and the writer."""

    kept: dict
    sample: list[str]
    claims: list[dict]


# Only previously listed keys can change from listed to missing.
def board_records(records: dict, ats: str, board: str, listed: bool = False) -> dict:
    prefix = f"{ats}:{board}:"
    return {key: value for key, value in records.items()
            if key.startswith(prefix) and (not listed or value["status"] == "listed")}


# Stable IDs let the checks and notes find their original claim.
def claim(board: str, kind: str, value, key: str | None = None) -> dict:
    return {"claim_id": f"{key or board}/{kind}", "board": board, "kind": kind, "key": key, "value": value}


# Rule input comes from the adapter; independent evidence reads the capture again later.
def compare(capture: Capture, seen: dict, criteria: Criteria, trace: Trace, raw_jobs: list[dict],
            planted: tuple[str, str, int] | None) -> Compared:
    name, ats = capture.board.name, capture.board.ats
    prior = board_records(seen["records"], ats, name)
    baseline = name not in seen["captures"]
    fresh = set(capture.postings) - prior.keys()
    missing = set(board_records(prior, ats, name, listed=True)) - capture.postings.keys()
    sample = sorted(missing)[:3] + sorted(capture.postings)[:2] if name == "stripe" else []
    trace._add("compare", board=name, pre_seen_version=seen["version"], baseline=baseline,
               new=sorted(fresh), missing=sorted(missing), sample=sample,
               prior_sample_sources={key: prior[key]["source"] for key in sample if key in missing})
    kept = {}
    for key, posting in capture.postings.items():
        if not baseline and key not in fresh:
            continue
        verdict = judge(posting, criteria).verdict
        trace._add("rule", board=name, key=key, label="first_seen" if baseline else "new",
                   raw_file=capture.source["raw_file"], verdict=verdict)
        if verdict["verdict"] == RELEVANT:
            kept[key] = posting
    fetched = next(row["fetched"] for row in reversed(trace.rows)
                   if row["event"] == "fetch" and row["board"] == name)
    counts = {"fetched": fetched, "new": BASELINE if baseline else len(fresh),
              "missing": len(missing), "kept": len(kept)}
    if planted and planted[0] == name:
        counts[planted[1]] = planted[2]
    rows = [claim(name, kind, count) for kind, count in counts.items()]
    # Workplace mode is not exposed by Posting, so project the Ashby field onto this claim.
    raw = {str(job["id"]): job for job in raw_jobs}
    for key, posting in kept.items():
        jd = strip_html(posting.content)
        pay = salaries_in(jd)
        remote = (str(raw[str(posting.id)].get("workplaceType")).casefold() == "remote"
                  if ats == "ashby" else bool(REMOTE.search(posting.location)))
        values = {"still_live": True, "new": BASELINE if baseline else True,
                  "location": posting.location, "remote": remote,
                  "sponsorship": "no 'no sponsorship' phrase found in the posting text",
                  "pay": [min(pay), max(pay)] if len(pay) >= 2 else None}
        rows.extend(claim(name, kind, value, key) for kind, value in values.items())
    rows.extend(claim(name, "still_live", True, key) for key in sample if key not in kept)
    return Compared(kept, sample, rows)


# Give the writer the current listed facts so it can reconcile them under the lock.
def seen_updates(capture: Capture) -> dict:
    source = capture.source
    result = {}
    for key, posting in capture.postings.items():
        result[key] = {"title": posting.title, "location": posting.location, "status": "listed",
                       "first_seen": source["fetched_at"], "last_seen": source["fetched_at"],
                       "source": source, "first_seen_source": source}
    return result
