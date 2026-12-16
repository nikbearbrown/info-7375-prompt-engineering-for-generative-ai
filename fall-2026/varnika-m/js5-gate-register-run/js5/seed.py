"""The controlled failure (SEEDED) and its recovery proposal. Everything this writes is labeled SEEDED.

    python3 -m js5.seed remove LIVE_RUN BOARD POSTING_ID      # a copy of a live run with one posting removed
    python3 -m js5.seed recovery PROPOSAL_RUN POSTING_ID      # the proposal without that posting: new fingerprint, new expiry

"Remove" simulates a posting that closed after my yes. It never edits the real run: it writes a new run record and a
new body under controlled-failure/seeded/, with source "seeded". The started_at stays the real fetch's time, because
the bytes are that fetch's bytes minus one posting.
"""

import argparse
import gzip
import hashlib
import json
import sys

from js5.common import EXPIRY, ROOT, iso, now_utc, read_json, write_json
from js5.propose import fingerprint, review_sheet

OUT = ROOT / "controlled-failure"


def remove(live_run, board, posting_id):
    record = read_json(ROOT / "jobs" / "runs" / ("%s.json" % live_run))
    seeded_id = "%s-SEEDED" % live_run
    for entry in record["boards"]:
        if entry["key"] != board:
            continue
        attempt = entry["attempts"][-1]
        body = gzip.decompress((ROOT / attempt["raw_file"]).read_bytes())
        data = json.loads(body.decode("utf-8"))
        jobs = data if board.startswith("lever/") else data["jobs"]
        kept = [job for job in jobs if str(job.get("id")) != posting_id]
        if len(kept) != len(jobs) - 1:
            raise SystemExit("posting %s is not exactly once on %s" % (posting_id, board))
        new_data = kept if board.startswith("lever/") else dict(data, jobs=kept)
        new_body = json.dumps(new_data, ensure_ascii=False).encode("utf-8")
        raw = "controlled-failure/seeded/%s--%s--SEEDED.body.gz" % (live_run, board.replace("/", "-"))
        (ROOT / raw).parent.mkdir(parents=True, exist_ok=True)
        (ROOT / raw).write_bytes(gzip.compress(new_body))
        attempt.update(raw_file=raw, raw_sha256=hashlib.sha256(new_body).hexdigest())
        entry["postings"] = len(kept)
    record.update(run_id=seeded_id, source="seeded", seeded=True, seeded_at=iso(now_utc()),
                  note="SEEDED from live run %s: posting %s removed from %s, to simulate it closing after the "
                       "approval. started_at is the real fetch's time." % (live_run, posting_id, board))
    path = OUT / "seeded" / ("%s.json" % seeded_id)
    write_json(path, record)
    print("SEEDED run record %s (%s minus %s)" % (path.relative_to(ROOT), live_run, posting_id))


def recovery(proposal_run, posting_id):
    old = read_json(ROOT / "runs" / proposal_run / "proposal.json")
    items = [item for item in old["items"] if item["id"] != posting_id]
    if len(items) != len(old["items"]) - 1:
        raise SystemExit("posting %s is not in the proposal" % posting_id)
    created = now_utc()
    scope = dict(old["scope"], seeded=True, derived_from={
        "proposal_fingerprint": old["fingerprint"], "removed": posting_id,
        "because": "SEEDED: the re-check against a seeded copy of fetch 2 found it GONE"})
    new = {"label": "SEEDED recovery proposal (controlled failure)", "scope": scope, "items": items,
           "created_at": iso(created), "expires_at": iso(created + EXPIRY)}
    new["fingerprint"] = fingerprint(new)
    path = OUT / "recovery" / "proposal.json"
    write_json(path, new)
    numbers = read_json(ROOT / "runs" / proposal_run / "numbers.json")
    numbers.update(in_batch=len(items))
    (path.parent / "review-sheet.md").write_text(
        "**SEEDED recovery proposal.** The same batch as `runs/%s/proposal.json` minus posting `%s`.\n\n" % (
            proposal_run, posting_id) + review_sheet(new, numbers) + "\n", encoding="utf-8")
    print("SEEDED recovery proposal %s: %d items, fingerprint %s (old %s), expires %s" % (
        path.relative_to(ROOT), len(items), new["fingerprint"][:16], old["fingerprint"][:16], new["expires_at"]))


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = parser.add_subparsers(dest="command", required=True)
    r = sub.add_parser("remove")
    r.add_argument("live_run")
    r.add_argument("board")
    r.add_argument("posting_id")
    v = sub.add_parser("recovery")
    v.add_argument("proposal_run")
    v.add_argument("posting_id")
    args = parser.parse_args(argv)
    if args.command == "remove":
        remove(args.live_run, args.board, args.posting_id)
    else:
        recovery(args.proposal_run, args.posting_id)
    return 0


if __name__ == "__main__":
    sys.exit(main())
