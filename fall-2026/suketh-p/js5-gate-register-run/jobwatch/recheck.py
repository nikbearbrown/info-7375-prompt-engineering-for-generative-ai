"""jobwatch/recheck.py: the recheck receipt in the student's APPROVAL.md: "The later lookup
timestamp belongs in the recheck receipt. If a recheck finds a material change to the posting, the
revised proposal gets a new fingerprint and comes back to me." Claude Code wrote it on 2026-12-11,
test-first (tests/test_recheck.py).

receipt() compares a later lookup run at each posting's own address (R6) with a saved proposal,
posting by posting. It reads saved files only and makes no request. For each posting it records the
later lookup's time, outcome, HTTP status and saved answer, and one result:
- "unchanged": the answer names the posting, and the content hash of the fields the proposal rests
  on (title, location, description: jobwatch.postingchecks.content_sha256) is the proposal's;
- "changed": the same posting with another content hash; the fields that differ from the capture
  the proposal names are listed;
- "not open": the lookup did not find it open (not found, or no answer);
- "another posting": the answer names a different posting;
- "not looked up": the run has no lookup for it.
The proposal stands only if every posting comes back unchanged. Any other result sends a revised
proposal, with a new fingerprint, back to the approver. That is Claude Code's reading of "material
change": any difference in the three fields counts, and the student judges whether it matters. An
answer whose SHA-256 differs from its trace, or an open record with no saved answer, is refused
rather than compared.

Usage (from the JS5 folder):
  python3 -B -m jobwatch.recheck --proposal proposals/P-2026-12-11-2.json --run runs/2026-12-11-recheck-1 --out proposals/rechecks
It writes RUN_ID--PROPOSAL_ID.json and .md under --out, once. Paths are read from the JS5 folder,
or from --root FOLDER."""

import argparse
import gzip
import hashlib
import json
from pathlib import Path

from jobwatch import gate, postingchecks

PROJECT_ROOT = Path(__file__).resolve().parent.parent
FIELDS = ("title", "location", "description")
RESULTS = ("unchanged", "changed", "not open", "another posting", "not looked up")
STANDS = "every posting came back unchanged: the proposal, as fingerprinted, still describes them"
BACK = "not every posting came back unchanged: a revised proposal, with a new fingerprint, goes back to the approver"


def _item(root, run_dir, item, record, captured):
    found = {"board": item["board"], "key": item["key"], "result": "not looked up", "checked_at": None,
             "outcome": None, "status": None, "answer": None, "names": None,
             "content_sha256": {"proposed": item["content_sha256"], "now": None}, "changed_fields": []}
    if record is None:
        return found
    found.update(checked_at=record["requested_at"], outcome=record["outcome"], status=record["status"])
    if not record.get("raw"):
        if record["outcome"] == "open":
            raise ValueError(f"{item['board']} {item['key']}: recorded open, but no answer was saved")
        found["result"] = "not open"
        return found
    body = gzip.decompress((Path(root) / run_dir / record["raw"]).read_bytes())
    if hashlib.sha256(body).hexdigest() != record["sha256"]:
        raise ValueError(f"{run_dir}/{record['raw']} does not match the SHA-256 in its trace")
    found["answer"] = {"path": f"{Path(run_dir).as_posix()}/{record['raw']}", "sha256": record["sha256"]}
    if record["outcome"] != "open":
        found["result"] = "not open"
        return found
    answer = json.loads(body)
    found["names"] = str(answer["id"])
    if found["names"] != item["key"]:
        found["result"] = "another posting"
        return found
    now = {"board": item["board"], "key": item["key"], "title": answer["title"],
           "location": answer["location"]["name"], "description": answer["content"]}
    found["content_sha256"]["now"] = postingchecks.content_sha256(now)
    if found["content_sha256"]["now"] == item["content_sha256"]:
        found["result"] = "unchanged"
    else:
        found["result"] = "changed"
        then = captured[(item["board"], item["key"])]
        found["changed_fields"] = [name for name in FIELDS if now[name] != then[name]]
    return found


def receipt(proposal, *, run_dir, root):
    """-> the recheck receipt of one proposal against one later lookup run."""
    trace = json.loads((Path(root) / run_dir / "trace.json").read_text(encoding="utf-8"))
    records = {(record["board"], record["key"]): record for record in trace["items"]}
    captured = postingchecks.read_capture(Path(root) / proposal["scope"]["capture"]["run"])
    items = [_item(root, run_dir, item, records.get((item["board"], item["key"])), captured)
             for item in proposal["items"]]
    stands = all(item["result"] == "unchanged" for item in items)
    return {"schema": "js5-recheck/1",
            "proposal": {"id": proposal["id"], "fingerprint": gate.fingerprint(proposal)},
            "run": {"path": Path(run_dir).as_posix(), "run_id": trace["run_id"]},
            "items": items, "stands": stands, "next": STANDS if stands else BACK}


def _details(item):
    if item["checked_at"] is None:
        return "no lookup in this run"
    status = "" if item["status"] is None else f", HTTP {item['status']}"
    parts = [f"{item['outcome']}{status}, at {item['checked_at']}"]
    if item["result"] == "another posting":
        parts.append(f"the answer names posting {item['names']}")
    if item["changed_fields"]:
        parts.append("changed: " + ", ".join(item["changed_fields"]))
    return "; ".join(parts)


def markdown(found):
    lines = [f"# Recheck receipt: {found['run']['run_id']} against {found['proposal']['id']}", "",
             "Written by `python3 -B -m jobwatch.recheck` from saved files only; it makes no request.", "",
             f"- Proposal: {found['proposal']['id']}, fingerprint (SHA-256) `{found['proposal']['fingerprint']}`",
             f"- Later lookups: `{found['run']['path']}` (run {found['run']['run_id']})",
             f"- Next: {found['next']}", "",
             "| Posting | Result | Details |", "|---|---|---|"]
    lines += [f"| {item['board']} {item['key']} | {item['result']} | {_details(item)} |" for item in found["items"]]
    return "\n".join(lines) + "\n"


def main(argv=None, *, root=None):
    parser = argparse.ArgumentParser(prog="python3 -B -m jobwatch.recheck", description=__doc__.splitlines()[0])
    parser.add_argument("--proposal", required=True)
    parser.add_argument("--run", required=True)
    parser.add_argument("--out", required=True)
    parser.add_argument("--root", help="read and write under this folder instead of the JS5 folder")
    args = parser.parse_args(argv)
    root = Path(args.root) if args.root else Path(root) if root is not None else PROJECT_ROOT
    proposal = json.loads((root / args.proposal).read_text(encoding="utf-8"))
    found = receipt(proposal, run_dir=args.run, root=root)
    name = f"{found['run']['run_id']}--{proposal['id']}"
    written = [f"{args.out}/{name}.json", f"{args.out}/{name}.md"]
    (root / args.out).mkdir(parents=True, exist_ok=True)
    try:
        with open(root / written[0], "x", encoding="utf-8") as fh:
            json.dump(found, fh, indent=1, ensure_ascii=False)
            fh.write("\n")
    except FileExistsError:
        print(f"refused: {written[0]} exists; a receipt is written once")
        return 1
    with open(root / written[1], "x", encoding="utf-8") as fh:
        fh.write(markdown(found))
    counts = [f"{sum(item['result'] == result for item in found['items'])} {result}" for result in RESULTS
              if any(item["result"] == result for item in found["items"])]
    print(f"recheck {found['run']['run_id']} of {proposal['id']}: {', '.join(counts)}")
    for item in found["items"]:
        print(f"  {item['board']} {item['key']}: {item['result']} ({_details(item)})")
    print(f"  next: {found['next']}")
    print(f"  written: {', '.join(written)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
