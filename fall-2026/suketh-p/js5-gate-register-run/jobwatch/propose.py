"""The gate's input, built from saved files only (no request): the queue of postings the agent
does not skip, in the filter's rank order, and one batch proposal (jobwatch.gate.new_proposal)
whose postings each carry the four checks and their evidence (jobwatch.postingchecks).

  python3 -B -m jobwatch.propose queue --capture runs/CAPTURE --audit audit/RUN/audit.jsonl \
      --lookups runs/LOOKUPS --out proposals/queue-CAPTURE.json
  python3 -B -m jobwatch.propose proposal --id P-ID --queue proposals/queue-CAPTURE.json \
      --batch 1 [--posting "BOARD KEY" ...] --lookups runs/L1 --lookups runs/L2 \
      --persona persona/alex_morgan.json --out proposals

Claude Code's readings (2026-12-11), open to the student's revision in APPROVAL.md:
- The queue holds the capture's postings whose verdict is not skip (escalate, defer or keep), in
  the filter's rank order, as the lookups given at queue time leave them. The queue file is a
  record: a later lookup changes the checks in a proposal, never the queue's order.
- Batch N is the Nth slice of up to 8 queue entries (the review budget). A smaller batch, which
  APPROVAL.md allows under a new fingerprint, is named postings of one batch. Every queue entry
  outside the proposal is listed as a deferred key.
- A proposal's checks come from the capture and the latest record across the lookups given.
"""

import argparse
import datetime as dt
import hashlib
import json
from pathlib import Path

from jobwatch import gate, postingchecks

QUEUE_SCHEMA = "js5-queue/1"


def _sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def _one_line(text):
    """Posting text is input data: it may not add lines or headings to the page."""
    return " ".join(str(text).split())


def queue(*, capture, audit, lookups):
    postings = postingchecks.read_capture(capture)
    records = {}
    for line in Path(audit).read_text(encoding="utf-8").splitlines():
        if line.strip():
            record = json.loads(line)
            records[(record["board"], record["key"])] = record
    if set(records) != set(postings):
        raise ValueError(f"the audit {Path(audit).as_posix()} and the capture list different postings")
    looked_up = postingchecks.read_lookups(lookups)
    items, captured = [], {}
    for where, posting in postings.items():
        captured[where[0]] = posting["captured_at"]
        checks = postingchecks.checks_for(where[0], posting, looked_up.get(where))
        found = postingchecks.verdict(records[where], checks)
        if found["verdict"] != "skip":
            items.append({"rank": records[where]["rank"], "board": where[0], "key": where[1],
                          "title": posting["title"], "verdict": found["verdict"], "reasons": found["reasons"]})
    items.sort(key=lambda entry: entry["rank"])
    return {"schema": QUEUE_SCHEMA, "batch_size": gate.REVIEW_BUDGET, "boards": sorted(captured),
            "capture": {"run": Path(capture).as_posix(), "captured_at": dict(sorted(captured.items()))},
            "filter": {"version": ", ".join(sorted({r["filter_version"] for r in records.values()})),
                       "audit": Path(audit).as_posix(), "sha256": _sha(audit)},
            "lookups": [Path(p).as_posix() for p in lookups], "items": items}


def proposal(proposal_id, *, queue, batch, lookups, persona, issued_at, postings=()):
    queued = json.loads(Path(queue).read_text(encoding="utf-8"))
    entries, size = queued["items"], queued["batch_size"]
    sliced = entries[(batch - 1) * size:batch * size] if batch >= 1 else []
    if not sliced:
        raise ValueError(f"the queue has no batch {batch}: {len(entries)} postings in batches of up to {size}")
    in_batch = {gate.label(entry) for entry in sliced}
    for name in postings:
        if name not in in_batch:
            raise ValueError(f"{name} is not in batch {batch} of the queue")
    chosen = [entry for entry in sliced if gate.label(entry) in set(postings)] if postings else sliced
    captured = postingchecks.read_capture(queued["capture"]["run"])
    looked_up = postingchecks.read_lookups(lookups)
    items = []
    for entry in chosen:
        where = (entry["board"], entry["key"])
        checks = postingchecks.checks_for(where[0], captured[where], looked_up.get(where))
        items.append(postingchecks.gate_item(captured[where], checks))
    taken = {gate.label(entry) for entry in chosen}
    scope = {"boards": queued["boards"], "capture": queued["capture"], "filter": queued["filter"],
             "persona": {"path": Path(persona).as_posix(), "sha256": _sha(persona)},
             "queue": {"path": Path(queue).as_posix(), "sha256": _sha(queue)},
             "lookups": [Path(p).as_posix() for p in lookups]}
    return gate.new_proposal(proposal_id, items=items, scope=scope, issued_at=issued_at, batch=batch,
                             queue_total=len(entries),
                             deferred_keys=[gate.label(e) for e in entries if gate.label(e) not in taken])


def page(found):
    """The review page for the approver, written from the proposal; it is not part of the fingerprint."""
    batch, scope = found["batch"], found["scope"]
    lines = [
        f"# Proposal {found['id']}", "",
        "For the approver to read before deciding. The proposal is the JSON file beside this page; this "
        "page is written from it and is not part of the fingerprint.", "",
        f"Fingerprint (SHA-256): `{gate.fingerprint(found)}`", "",
        f"- Issued {found['issued_at']}, expires {found['expires_at']}",
        f"- Action: {found['action']}",
        f"- Target: {found['target']}",
        f"- Reason: {found['reason']}",
        f"- Effects: {found['effects']}",
        f"- Rollback: {found['rollback']}",
        f"- Scope: boards {', '.join(scope['boards'])}; capture `{scope['capture']['run']}`; filter "
        f"{scope['filter']['version']} (`{scope['filter']['audit']}`); persona `{scope['persona']['path']}` "
        f"({scope['persona']['sha256'][:12]}…); queue `{scope['queue']['path']}` ({scope['queue']['sha256'][:12]}…); "
        f"lookups {', '.join(f'`{p}`' for p in scope['lookups']) or 'none'}",
        f"- Batch {batch['index']}: {batch['size']} postings of {batch['queue_total']} in the queue; deferred "
        f"keys: {', '.join(batch['deferred_keys']) or 'none'}"]
    for number, item in enumerate(found["items"], 1):
        checks = item["checks"]
        live, authorization, pay = checks.get("live"), checks["authorization"], checks["pay"]
        shown_authorization = ("silent (the reader found no sponsorship wording)" if authorization["status"] == "silent"
                               else f"{authorization['status']}: {_one_line(authorization['passage'])}")
        shown_pay = {"stated": _one_line(pay["passage"]), "placeholder": f"{_one_line(pay['passage'])} (pay unverified)",
                     "not stated": "pay not stated"}[pay["status"]]
        lines += ["", f"## {number}. {_one_line(item['title'])}", "",
                  f"- Posting: {gate.label(item)}, {item['url']}",
                  f"- Live: {live['status']}, checked {live['checked_at']}" if live else "- Live: no evidence yet",
                  f"- Location: {checks['location']['status']}: {_one_line(item['location'])}",
                  f"- Authorization: {shown_authorization}",
                  f"- Pay: {shown_pay}",
                  f"- Content hash: `{item['content_sha256']}`",
                  "- Evidence: " + "; ".join(f"{name} `{check['evidence']['path']}` ({check['evidence']['sha256'][:12]}…)"
                                             for name, check in checks.items())]
    return "\n".join(lines) + "\n"


def main(argv=None):
    parser = argparse.ArgumentParser(prog="python3 -B -m jobwatch.propose",
                                     description="JS5: the queue and one batch proposal for the gate (offline).")
    commands = parser.add_subparsers(dest="command", required=True)
    made = commands.add_parser("queue", help="write the queue of postings the agent does not skip")
    made.add_argument("--capture", required=True)
    made.add_argument("--audit", required=True)
    made.add_argument("--lookups", action="append", default=[])
    made.add_argument("--out", required=True)
    batch = commands.add_parser("proposal", help="write one batch proposal and its review page")
    batch.add_argument("--id", required=True)
    batch.add_argument("--queue", required=True)
    batch.add_argument("--batch", type=int, required=True)
    batch.add_argument("--posting", action="append", default=[], metavar="'BOARD KEY'")
    batch.add_argument("--lookups", action="append", default=[])
    batch.add_argument("--persona", required=True)
    batch.add_argument("--issued-at", default=None, help="UTC, for example 2026-12-11T17:00:00Z; default now")
    batch.add_argument("--out", required=True)
    args = parser.parse_args(argv)
    if args.command == "queue":
        found = queue(capture=args.capture, audit=args.audit, lookups=args.lookups)
        out = Path(args.out)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(found, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
        batches = -(-len(found["items"]) // found["batch_size"])
        print(f"queue: {len(found['items'])} postings the agent does not skip, in {batches} batches of up to "
              f"{found['batch_size']}")
        print(f"  written: {out.as_posix()}")
        return
    issued_at = args.issued_at or dt.datetime.now(dt.timezone.utc).strftime(gate.TIME_FORMAT)
    found = proposal(args.id, queue=args.queue, batch=args.batch, postings=args.posting, lookups=args.lookups,
                     persona=args.persona, issued_at=issued_at)
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    (out / f"{args.id}.json").write_text(json.dumps(found, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    (out / f"{args.id}.md").write_text(page(found), encoding="utf-8")
    print(f"proposal {args.id}: batch {args.batch}, {found['batch']['size']} postings of "
          f"{found['batch']['queue_total']} in the queue; expires {found['expires_at']}")
    print(f"  fingerprint (SHA-256): {gate.fingerprint(found)}")
    print(f"  written: {out.as_posix()}/{args.id}.json, {out.as_posix()}/{args.id}.md")


if __name__ == "__main__":
    main()
