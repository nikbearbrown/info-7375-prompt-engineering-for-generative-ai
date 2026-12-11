"""The four checks APPROVAL.md asks for on each posting (liveness, location, work authorization
and pay), each pointing to its evidence; the posting's content hash; and the agent's screening
verdict under the student's outcome rules. It reads saved files only and makes no request.

Evidence points to a saved body: its path, the SHA-256 of the decompressed body (as every trace
records it), the field read (for example "jobs[17].content") and, for a passage, its span: the
first and last-plus-one characters in jobwatch.evidence.plain(field), the text the readers read.

Claude Code's readings (2026-12-11), open to the student's revision in APPROVAL.md:
- The content hash is the SHA-256 of the canonical JSON (sorted keys, compact separators, UTF-8)
  of the fields the filter reads, as saved: board, key, title, location and description.
- Location follows the filter's reading of the location field (jobwatch.location.classify): a
  U.S. place is a match, only places outside the U.S. a mismatch, anything else unclear.
- Authorization takes jobwatch.postingfacts' overall reading. The passage is the first sentence
  of the kind that decided it; for "ambiguous", the first statement.
- Pay is the first range the pay reader finds. A range whose top is 10 or less in its currency
  is a placeholder, like the postings' own "$1 — $2 USD": shown as written, never read as pay.
- Liveness takes the lookup run's recorded outcome, from the latest record across the lookup
  runs given: "open" is live, "not found" unavailable, anything else unverified. It does not
  reopen the saved answer. The lookup run checked that answer's id when it fetched it
  (jobwatch/lookup.py), and the independent checker recomputes it from the raw bytes. A Linear
  posting is "listed" as of the capture when the capture lists it with isListed true.
- The verdict is the agent's screening view, before any decision or freshness test. It skips
  the filter's rejections and hard mismatches (unavailable, location, authorization), escalates
  hedged or ambiguous sponsorship wording, and defers the filter's review, an unclear location,
  unverified liveness and a posting with no record. Everything else is kept. Silent sponsorship
  is kept with a note, because APPROVAL.md lets the approver accept it as "sponsorship unknown".
  When reasons disagree, skip comes before escalate, then defer, then keep; every reason is kept.
"""

import gzip
import hashlib
import json
from pathlib import Path

from jobwatch import evidence, location, postingfacts

PLACEHOLDER_TOP_CENTS = 1000
HARD_AUTHORIZATION = ("does-not-sponsor", "citizen-or-clearance")
ESCALATED_AUTHORIZATION = ("hedged", "ambiguous")
ORDER = ("skip", "escalate", "defer", "keep")
LOCATION_STATUS = {"us": "match", "outside": "mismatch", "unresolved": "unclear"}
LIVE_STATUS = {"open": "live", "not found": "unavailable"}
SILENT_NOTE = "sponsorship unknown: on a list only if the approver acknowledges it"


def _field(board, name):
    """The saved field each check reads, by board ("ashby/..." or "greenhouse/...")."""
    if board.startswith("ashby/"):
        return {"location": "location", "description": "descriptionHtml", "listed": "isListed"}[name]
    return {"location": "location.name", "description": "content"}[name]


def read_capture(run_dir):
    """-> {(board, key): posting} for every board whose request was usable, with where each came from."""
    run_dir = Path(run_dir)
    trace = json.loads((run_dir / "trace.json").read_text(encoding="utf-8"))
    postings = {}
    for event in trace["events"]:
        if event.get("event") != "request" or event.get("outcome") != "usable":
            continue
        body = gzip.decompress((run_dir / event["raw"]).read_bytes())
        if hashlib.sha256(body).hexdigest() != event["sha256"]:
            raise ValueError(f"{event['raw']} does not match the SHA-256 in {run_dir.as_posix()}/trace.json")
        board, ashby = event["board"], event["board"].startswith("ashby/")
        for index, job in enumerate(json.loads(body)["jobs"]):
            key = job["jobUrl"] if ashby else str(job["id"])
            postings[(board, key)] = {
                "board": board, "key": key, "title": job["title"],
                "location": job["location"] if ashby else job["location"]["name"],
                "description": job["descriptionHtml"] if ashby else job["content"],
                "url": job["jobUrl"] if ashby else job["absolute_url"],
                "listed": job["isListed"] if ashby else None,
                "captured_at": event["at"],
                "source": {"path": f"{run_dir.as_posix()}/{event['raw']}", "sha256": event["sha256"], "index": index},
            }
    return postings


def content_sha256(posting):
    fields = {name: posting[name] for name in ("board", "key", "title", "location", "description")}
    canonical = json.dumps(fields, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def _evidence(posting, name, span=None):
    found = {"path": posting["source"]["path"], "sha256": posting["source"]["sha256"],
             "field": f"jobs[{posting['source']['index']}].{_field(posting['board'], name)}"}
    if span is not None:
        found["span"] = list(span)
    return found


def location_check(posting):
    return {"status": LOCATION_STATUS[location.classify(posting["location"])["outcome"]],
            "passage": posting["location"], "evidence": _evidence(posting, "location")}


def authorization_check(posting):
    reading = postingfacts.authorization(evidence.plain(posting["description"]))
    deciding = [s for s in reading.statements if s.kind == reading.overall] or list(reading.statements)
    if not deciding:
        return {"status": reading.overall, "passage": "", "evidence": _evidence(posting, "description")}
    first = deciding[0]
    return {"status": reading.overall, "passage": first.sentence,
            "evidence": _evidence(posting, "description", (first.start, first.end))}


def pay_check(posting):
    ranges = postingfacts.pay_ranges(evidence.plain(posting["description"]))
    if not ranges:
        return {"status": "not stated", "passage": "", "evidence": _evidence(posting, "description")}
    first = ranges[0]
    return {"status": "placeholder" if first.high_cents <= PLACEHOLDER_TOP_CENTS else "stated",
            "passage": first.text, "evidence": _evidence(posting, "description", (first.start, first.end))}


def read_lookups(run_dirs):
    """-> {(board, key): the latest lookup record across these lookup runs}."""
    found = {}
    for run_dir in map(Path, run_dirs):
        trace = json.loads((run_dir / "trace.json").read_text(encoding="utf-8"))
        for item in trace["items"]:
            record = {"outcome": item["outcome"], "status": item["status"], "requested_at": item["requested_at"],
                      "path": f"{run_dir.as_posix()}/{item['raw']}", "sha256": item["sha256"]}
            where = (item["board"], item["key"])
            if where not in found or record["requested_at"] > found[where]["requested_at"]:
                found[where] = record
    return found


def live_check(board, posting=None, lookup=None):
    """A Linear posting from the capture; a Greenhouse posting from its lookup. None without evidence."""
    if board.startswith("ashby/"):
        if posting is None:
            return None
        return {"status": "listed" if posting["listed"] is True else "unverified",
                "checked_at": posting["captured_at"], "evidence": _evidence(posting, "listed")}
    if lookup is None:
        return None
    status = LIVE_STATUS.get(lookup["outcome"], "unverified")
    found = {"path": lookup["path"], "sha256": lookup["sha256"]}
    if status == "live":
        found["field"] = "id"
    return {"status": status, "checked_at": lookup["requested_at"], "evidence": found}


def checks_for(board, posting=None, lookup=None):
    found = {}
    live = live_check(board, posting, lookup)
    if live is not None:
        found["live"] = live
    if posting is not None:
        found.update(location=location_check(posting), authorization=authorization_check(posting),
                     pay=pay_check(posting))
    return found


def verdict(record, checks):
    """record: the filter's audit record, or None for a posting the capture does not list."""
    found = []
    if record is None:
        if "live" not in checks:
            found.append(("defer", "not in the capture, and no lookup"))
    elif record["fate"] == "rejected":
        found.append(("skip", f"the filter rejects it ({', '.join(record['reasons'])})"))
    elif record["fate"] == "review":
        found.append(("defer", f"the filter holds it for review ({', '.join(record['review_reasons'])})"))
    live = checks.get("live")
    if live is not None and live["status"] == "unavailable":
        found.append(("skip", f"unavailable at its own address (checked {live['checked_at']})"))
    elif live is not None and live["status"] == "unverified":
        found.append(("defer", f"liveness unverified (checked {live['checked_at']})"))
    where = checks.get("location")
    if where is not None and where["status"] == "mismatch":
        found.append(("skip", f"location mismatch ({where['passage']})"))
    elif where is not None and where["status"] == "unclear":
        found.append(("defer", f"location needs clarification ({where['passage']})"))
    authorization = checks.get("authorization", {}).get("status")
    if authorization in HARD_AUTHORIZATION:
        found.append(("skip", f"authorization mismatch ({authorization})"))
    elif authorization in ESCALATED_AUTHORIZATION:
        found.append(("escalate", f"sponsorship wording is {authorization}"))
    elif authorization == "silent":
        found.append(("keep", SILENT_NOTE))
    kinds = {kind for kind, _ in found}
    return {"verdict": next((kind for kind in ORDER if kind in kinds), "keep"),
            "reasons": [reason for _, reason in found]}


def gate_item(posting, checks):
    """The posting as the gate takes it (jobwatch.gate.new_proposal's items)."""
    return {"board": posting["board"], "key": posting["key"], "title": posting["title"],
            "location": posting["location"], "url": posting["url"],
            "content_sha256": content_sha256(posting), "checks": checks}
