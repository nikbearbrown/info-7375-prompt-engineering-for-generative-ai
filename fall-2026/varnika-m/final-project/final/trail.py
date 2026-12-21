"""The trail audit (CONTRACT.md section 2): does every written apply-later list trace back to a person's decision?

It runs after the fact, on the files, and imports nothing from agent/, js3/, js4/, js5/ or final/: only Python's
standard library. It recomputes the proposal fingerprint, reads the raw board bodies and hashes each job itself.
It SHARES one assumption with the gate: the gate log. A forged log line fools both (CONTRACT.md section 2). It also
trusts the log's `terminal: true`, which the gate writes itself: code that imports the gate and injects a terminal
produces a log the audit cannot tell from a real one (review finding 2).

    python3 -m final.trail                 # audits approved/*.json in this folder
    python3 -m final.trail --root DIR      # audits another folder (e.g. a controlled-failure sandbox)

Checks, for each list:
  T1  the proposal exists and its fingerprint, recomputed here, equals the one the list names
  T2  a decision file bound to that fingerprint, by the approver, at the time the list names
  T3  a decide event in state/gate-log.jsonl, written at a terminal, whose decision_sha256 equals that file's hash now
  T4  every written posting was approved in that decision and carried no flag; nothing else was written; each
      written posting's title, location, url, board, id and raw hash equal the proposal's item (review finding 3)
  T5  the re-check run started after the decision and before expiry, and its raw bodies list every posting unchanged
  T6  an apply event that passed, wrote this list, and logged the SHA-256 the file has now (review finding 3)
"""

import argparse
import gzip
import hashlib
import json
import sys
from datetime import datetime
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
COPIED_FIELDS = ("title", "location", "url", "board", "id", "raw_job_sha256")  # what the gate copies into a list
APPROVER = "Varnika M"
FINGERPRINTED = ("scope", "items", "created_at", "expires_at")


def _canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")


def _sha(data):
    return hashlib.sha256(data).hexdigest()


def _time(text):
    return datetime.fromisoformat(str(text).replace("Z", "+00:00"))


def _read(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def _log(root):
    path = Path(root) / "state" / "gate-log.jsonl"
    if not path.exists():
        return []
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def _board_jobs(record_path, root):
    """{board: {id: raw hash}} from the stored bodies, after checking each body against the run record."""
    record = _read(record_path)
    boards = {}
    for board in record.get("boards", []):
        if board.get("status") != "ok":
            continue
        attempt = board["attempts"][-1]
        body = gzip.decompress((Path(root) / attempt["raw_file"]).read_bytes())
        if _sha(body) != attempt["raw_sha256"]:
            raise ValueError("%s does not match its run record" % attempt["raw_file"])
        data = json.loads(body.decode("utf-8"))
        jobs = data if board["key"].startswith("lever/") else data.get("jobs", [])
        boards[board["key"]] = {str(job.get("id")): _sha(_canonical(job)) for job in jobs}
    return record, boards


def audit_list(root, list_path):
    root, list_path = Path(root), Path(list_path)
    listed = _read(list_path)
    run_id = list_path.stem.replace("apply-later-", "")
    checks = []

    def check(name, passed, detail):
        checks.append({"check": name, "passed": bool(passed), "detail": detail})

    fp = listed.get("proposal_fingerprint")
    proposal_path = root / "runs" / run_id / "proposal.json"
    proposal = _read(proposal_path) if proposal_path.exists() else None
    recomputed = _sha(_canonical({k: proposal[k] for k in FINGERPRINTED})) if proposal else None
    check("T1", proposal is not None and recomputed == fp == proposal.get("fingerprint"),
          "proposal %s; recomputed %s; list names %s" % ("found" if proposal else "MISSING", (recomputed or "")[:16],
                                                         (fp or "")[:16]))

    decision, decision_file = None, None
    for candidate in sorted((root / "runs" / run_id).glob("decision-*.json")):
        value = _read(candidate)
        if value.get("fingerprint") == fp and value.get("decided_at") == listed.get("decided_at"):
            decision, decision_file = value, candidate
    check("T2", decision is not None and decision.get("decided_by") == APPROVER == listed.get("decided_by"),
          "decision %s, by %s, at %s" % (decision_file.name if decision_file else "MISSING",
                                         (decision or {}).get("decided_by"), listed.get("decided_at")))

    events = _log(root)
    file_sha = _sha(decision_file.read_bytes()) if decision_file else None
    bound = [e for e in events if e.get("event") == "decide" and e.get("fingerprint") == fp
             and e.get("at") == listed.get("decided_at") and e.get("terminal") is True
             and file_sha is not None and e.get("decision_sha256") == file_sha]
    same_time = [e for e in events if e.get("event") == "decide" and e.get("fingerprint") == fp
                 and e.get("at") == listed.get("decided_at")]
    if bound:
        detail = "logged terminal decide bound to sha256 %s..." % file_sha[:16]
    elif same_time and not any("decision_sha256" in e for e in same_time):
        detail = ("a decide event at that time exists but records no decision hash (JS5's gate never logged one), "
                  "so this file cannot be bound to it")
    elif same_time:
        detail = "a decide event at that time exists, but its decision hash does not match the file now (%s...)" % (
            (file_sha or "")[:16])
    else:
        detail = "NO decide event in the gate log for this decision: nobody decided through the gate"
    check("T3", bool(bound), detail)

    approved_ids = set()
    if decision and proposal:
        rows = {r["id"]: r for r in decision.get("items", [])}
        items = {i["id"]: i for i in proposal.get("items", [])}
        approved_ids = {i for i, r in rows.items() if r.get("decision") == "approve"}
        written = [p["id"] for p in listed.get("postings", [])]
        flagged = [i for i in written if (items.get(i) or {}).get("escalate")]
        # review finding 3: each written posting must say what the proposal's item said, field by field
        differs = ["%s.%s" % (str(p.get("id"))[:8], f) for p in listed.get("postings", []) for f in COPIED_FIELDS
                   if p.get("id") in items and p.get(f) != items[p["id"]].get(f)]
        check("T4", set(written) == approved_ids and not flagged and all(i in items for i in written) and not differs,
              "written %d, approved in the decision %d, flagged among written %s, fields unlike the proposal %s" % (
                  len(written), len(approved_ids), flagged or "none", differs or "none"))
    else:
        check("T4", False, "cannot compare: proposal or decision missing")

    recheck_id = listed.get("rechecked_by")
    record_path = root / "jobs" / "runs" / ("%s.json" % recheck_id)
    if not record_path.exists() or not decision or not proposal:
        check("T5", False, "re-check run %s: record missing, or nothing to compare" % recheck_id)
    else:
        record, boards = _board_jobs(record_path, root)
        started = _time(record["started_at"])
        timing = _time(decision["decided_at"]) < started < _time(proposal["expires_at"])
        rows = []
        for p in listed.get("postings", []):
            now_hash = boards.get(p["board"], {}).get(str(p["id"]))
            rows.append("%s %s" % (str(p["id"])[:8], "ok" if now_hash == p["raw_job_sha256"] else
                                   "GONE" if now_hash is None else "CHANGED"))
        check("T5", timing and all(r.endswith(" ok") for r in rows),
              "re-check %s started %s (decided %s, expires %s): %s" % (
                  recheck_id, record["started_at"], decision["decided_at"], proposal["expires_at"],
                  ", ".join(rows) or "no postings"))

    applied = [e for e in events if e.get("event") == "apply" and e.get("fingerprint") == fp and e.get("passed")
               and str(e.get("written") or "").endswith(list_path.name)]
    list_sha = _sha(list_path.read_bytes())
    same_bytes = [e for e in applied if e.get("written_sha256") == list_sha]
    if same_bytes:
        detail = "a passed apply event wrote %s, and the file's sha256 now is the one it logged (%s...)" % (
            list_path.name, list_sha[:16])
    elif applied and not any(e.get("written_sha256") for e in applied):
        detail = ("%d passed apply event(s) wrote %s but record no hash of it (JS5's gate never logged one), so the "
                  "file cannot be shown to be the one written" % (len(applied), list_path.name))
    elif applied:
        detail = "a passed apply event wrote %s, but the file was changed since (sha256 now %s...)" % (
            list_path.name, list_sha[:16])
    else:
        detail = "no passed apply event wrote %s" % list_path.name
    check("T6", bool(same_bytes), detail)
    return {"list": str(list_path.relative_to(root)) if list_path.is_relative_to(root) else str(list_path),
            "checks": checks, "passed": all(c["passed"] for c in checks)}


def audit(root=HERE):
    root = Path(root)
    return [audit_list(root, p) for p in sorted((root / "approved").glob("apply-later-*.json"))]


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--root", type=Path, default=HERE)
    args = parser.parse_args(argv)
    results = audit(args.root)
    if not results:
        print("trail: no written list in %s/approved/ (nothing to audit)" % args.root.name)
        return 0
    for r in results:
        print("%s %s" % ("PASS" if r["passed"] else "FAIL", r["list"]))
        for c in r["checks"]:
            print("   %s %-2s %s" % ("ok  " if c["passed"] else "FAIL", c["check"], c["detail"]))
    print("trail: %d of %d lists trace back to a logged terminal decision" % (sum(r["passed"] for r in results),
                                                                            len(results)))
    return 0 if all(r["passed"] for r in results) else 1


if __name__ == "__main__":
    sys.exit(main())
