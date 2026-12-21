"""APPROVAL.md A7: the independent re-check. Is every approved posting still on the board, unchanged?

Independent of what it checks: it imports nothing from agent/, js3/ or js4/. It opens JS2's run record and the
stored raw responses itself, finds the job list with its own code, and hashes each job's own JSON object. It
never reads the filter's output; it reads only the ids and raw_job_sha256 values written in the proposal.

    python3 -m js5.recheck PROPOSAL_RUN RECHECK_RUN        # prints and saves runs/PROPOSAL_RUN/recheck-RECHECK_RUN.json
"""

import argparse
import gzip
import hashlib
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent


def _jobs(system, body):
    data = json.loads(body.decode("utf-8"))
    jobs = data if system == "lever" else data.get("jobs")
    if not isinstance(jobs, list):
        raise ValueError("%s: no job list in the stored response" % system)
    return jobs


def _hash(job):
    return hashlib.sha256(json.dumps(job, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
                          .encode("utf-8")).hexdigest()


def board_jobs(record_path, root):
    """{board key: {id: (hash, job)}} for every board the run read successfully; plus the run's facts."""
    record = json.loads(Path(record_path).read_text(encoding="utf-8"))
    boards = {}
    for board in record["boards"]:
        if board.get("status") != "ok":
            continue
        raw_file = board["attempts"][-1]["raw_file"]
        body = gzip.decompress((Path(root) / raw_file).read_bytes())
        if hashlib.sha256(body).hexdigest() != board["attempts"][-1]["raw_sha256"]:
            raise ValueError("%s: the stored body does not match the run record" % raw_file)
        boards[board["key"]] = {str(job.get("id")): (_hash(job), job) for job in _jobs(board["key"].split("/")[0], body)}
    facts = {"run_id": record["run_id"], "source": record.get("source"), "started_at": record["started_at"],
             "seeded": bool(record.get("seeded")), "note": record.get("note")}
    return boards, facts


def recheck(proposal, record_path, root=HERE, only=None, old_record_path=None):
    """One row per proposal item (or only the ids in `only`): present, unchanged, and what changed."""
    boards, facts = board_jobs(record_path, root)
    old = board_jobs(old_record_path, root)[0] if old_record_path else {}
    rows = []
    for item in proposal["items"]:
        if only is not None and item["id"] not in only:
            continue
        found = boards.get(item["board"], {}).get(item["id"])
        row = {"rank": item["rank"], "board": item["board"], "id": item["id"], "title": item["title"],
               "board_read": item["board"] in boards, "present": found is not None,
               "unchanged": found is not None and found[0] == item["raw_job_sha256"]}
        if found is not None and not row["unchanged"]:
            before = old.get(item["board"], {}).get(item["id"])
            if before:
                row["changed_fields"] = sorted(k for k in set(before[1]) | set(found[1])
                                               if before[1].get(k) != found[1].get(k))
        row["passed"] = row["board_read"] and row["present"] and row["unchanged"]
        rows.append(row)
    return {"checker": "js5/recheck.py (reads raw responses itself; imports nothing from agent/, js3/, js4/)",
            "proposal_fingerprint": proposal.get("fingerprint"), "recheck_run": facts, "rows": rows,
            "passed": bool(rows) and all(r["passed"] for r in rows)}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("proposal_run")
    parser.add_argument("recheck_run")
    args = parser.parse_args(argv)
    run_dir = HERE / "runs" / args.proposal_run
    proposal = json.loads((run_dir / "proposal.json").read_text(encoding="utf-8"))
    result = recheck(proposal, HERE / "jobs" / "runs" / ("%s.json" % args.recheck_run),
                     old_record_path=HERE / "jobs" / "runs" / ("%s.json" % args.proposal_run))
    out = run_dir / ("recheck-%s.json" % args.recheck_run)
    out.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    for r in result["rows"]:
        print("%2d %-8s %s %s" % (r["rank"], "ok" if r["passed"] else "GONE" if not r["present"] else "CHANGED",
                                  r["id"], r["title"]))
    print("re-check %s: %s (saved %s)" % (args.recheck_run, "passed" if result["passed"] else "FAILED", out))
    return 0 if result["passed"] else 1


if __name__ == "__main__":
    sys.exit(main())
