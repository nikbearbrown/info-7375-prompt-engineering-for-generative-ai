#!/usr/bin/env python3
"""Export and check the controlled-failure demonstration from a DayThread database, read-only.

    .venv/bin/python -B -m eval.demo_evidence --db <copy of var/daythread.sqlite> --out runs/demo/<name>

The database is copied to a temporary folder first and only the copy is opened, so the original
file is never written. The script records the original file's SHA-256, exports every table and
event, re-verifies the raw turn hashes, recomputes the current snapshot digest and checks it
against the approval and the receipt, and looks for each step of the reviewed recovery in the
event log. A step that is missing is reported as missing; nothing is filled in.

The damaged summary is not stored in the database (the Lab endpoint returns it to the page). It
is reproduced here from the fixed strings in server/scenarios.py with the same checker, and that
part of the output is labelled as a reproduction, not as a record of the demonstration.

Written by Claude (Opus 5.5), 2026-12-18.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import sqlite3
import tempfile
from pathlib import Path

from daythread import api
from daythread.api import DayThread

TABLES = ("sessions", "turns", "observations", "reports", "review_items", "proposals",
          "snapshot_requests", "decisions", "receipts", "events")


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1 << 16), b""):
            h.update(block)
    return h.hexdigest()


def dump(con: sqlite3.Connection) -> dict:
    con.row_factory = sqlite3.Row
    out = {}
    for t in TABLES:
        rows = [dict(r) for r in con.execute(f"SELECT * FROM {t}")]
        for r in rows:
            for k, v in list(r.items()):
                if k in ("detail", "body", "action", "check_row", "evidence") and isinstance(v, str):
                    try:
                        r[k] = json.loads(v)
                    except json.JSONDecodeError:
                        pass
        out[t] = rows
    return out


def steps(tables: dict) -> list[dict]:
    """The eight steps Aditya asked to have captured, each found in the records or reported missing."""
    ev = tables["events"]

    def first(pred):
        return next((e for e in ev if pred(e)), None)

    def cite(e):
        return None if e is None else {"seq": e["seq"], "at": e["at"], "kind": e["kind"], "ref": e["ref"],
                                       "detail": e["detail"]}

    lab = [s for s in tables["sessions"] if s["session_id"].startswith("lab-")]
    rev = first(lambda e: e["kind"] == "proposal_revised")
    old = rev["detail"]["supersedes"] if rev else None
    new = rev["ref"] if rev else None
    approve_old = first(lambda e: e["kind"] == "decision_recorded" and e["detail"]["proposal_id"] == old
                        and e["detail"]["decision"] == "approve")
    approve_new = first(lambda e: e["kind"] == "decision_recorded" and e["detail"]["proposal_id"] == new
                        and e["detail"]["decision"] == "approve")
    refused_old = first(lambda e: e["kind"] == "execution_refused" and e["ref"] == old
                        and e["detail"]["reason"] == "superseded_proposal")
    receipt = first(lambda e: e["kind"] == "receipt_written" and e["detail"]["proposal_id"] == new)
    dup = first(lambda e: e["kind"] == "execution_refused" and e["ref"] == new
                and e["detail"]["reason"] == "already_executed"
                and receipt is not None and e["seq"] > receipt["seq"])
    report = next((r for r in tables["reports"] if lab and r["session_id"] == lab[0]["session_id"]), None)
    raw = None
    if report:
        s = report["body"]["sentences"]
        raw = [{k: x[k] for k in ("sentence", "model_score", "threshold", "model_flag", "model_revision",
                                  "rules", "final")} for x in s]
    rec_body = next((r["body"] for r in tables["receipts"] if receipt and r["receipt_id"] == receipt["ref"]), None)
    return [
        {"step": "damaged summary (summary-only path)", "in_records": False,
         "note": "not stored in the database; the Lab endpoint returns it to the page. Its POST is in the "
                 "server log. See 'summary_reproduction' for the same computation re-run."},
        {"step": "raw model detection", "in_records": bool(raw and any(x["model_flag"] for x in raw)),
         "session": lab[0] if lab else None, "check_rows": raw,
         "events": [cite(e) for e in ev if lab and e["ref"] == lab[0]["session_id"]]},
        {"step": "original approval", "in_records": approve_old is not None, "event": cite(approve_old)},
        {"step": "material revision", "in_records": rev is not None, "event": cite(rev)},
        {"step": "superseded-proposal refusal", "in_records": refused_old is not None and
         (approve_old is None or refused_old["seq"] > approve_old["seq"]), "event": cite(refused_old)},
        {"step": "fresh approval", "in_records": approve_new is not None, "event": cite(approve_new)},
        {"step": "simulated receipt", "in_records": receipt is not None and bool(rec_body)
         and rec_body.get("simulated") is True and rec_body.get("delivered") is False,
         "event": cite(receipt), "receipt": rec_body},
        {"step": "duplicate-execution refusal", "in_records": dup is not None, "event": cite(dup)},
    ]


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--db", required=True, type=Path)
    ap.add_argument("--out", required=True, type=Path)
    ap.add_argument("--no-checker", action="store_true", help="skip the summary reproduction")
    args = ap.parse_args(argv)
    original_sha = sha256(args.db)
    with tempfile.TemporaryDirectory() as tmp:
        copy = Path(tmp) / "copy.sqlite"
        shutil.copy2(args.db, copy)
        con = sqlite3.connect(f"file:{copy}?mode=ro", uri=True)
        tables = dump(con)
        con.close()
        checker = None
        if not args.no_checker:
            from daythread.checker import load_checker
            checker = load_checker()
        dt = DayThread(copy, checker=checker)
        integrity = {s["session_id"]: {"ok": (r := dt.verify_raw(s["session_id"])).ok,
                                       "problems": list(r.problems)} for s in tables["sessions"]}
        digests = []
        with sqlite3.connect(copy) as c:
            c.row_factory = sqlite3.Row
            for item in c.execute("SELECT * FROM review_items"):
                content, p = dt._content(c, item)
                cur = api._digest(content)
                dec = c.execute("SELECT * FROM decisions WHERE proposal_id = ? ORDER BY seq DESC LIMIT 1",
                                (p["proposal_id"],)).fetchone()
                rc = c.execute("SELECT body FROM receipts WHERE proposal_id = ?", (p["proposal_id"],)).fetchone()
                digests.append({"review_item_id": item["review_item_id"], "current_proposal_id": p["proposal_id"],
                                "recomputed_digest": cur,
                                "decision_digest": dec["snapshot_digest"] if dec else None,
                                "receipt_digest": json.loads(rc["body"])["snapshot_digest"] if rc else None,
                                "all_equal": bool(dec and rc and cur == dec["snapshot_digest"]
                                                  == json.loads(rc["body"])["snapshot_digest"])})
        repro = None
        if checker is not None:
            from server.scenarios import SUMMARY_DAMAGED, SUMMARY_FULL
            repro = {"label": "reproduction with the same checker after the demonstration, not a record of it",
                     "summary_full": SUMMARY_FULL, "summary_full_concerns": list(dt.summary_only_concerns(SUMMARY_FULL)),
                     "summary_damaged": SUMMARY_DAMAGED,
                     "summary_damaged_concerns": list(dt.summary_only_concerns(SUMMARY_DAMAGED)),
                     "model_revision": checker.model_revision, "threshold": checker.threshold}
    found = steps(tables)
    out = {"schema": "daythread.demo-evidence/1", "source_db_sha256": original_sha,
           "source_db_bytes": args.db.stat().st_size, "raw_integrity": integrity,
           "digest_chain": digests, "steps": found, "summary_reproduction": repro,
           "other_refusals": [e for e in tables["events"] if e["kind"] in ("decision_refused",)],
           "tables": tables}
    args.out.mkdir(parents=True, exist_ok=True)
    (args.out / "evidence.json").write_text(json.dumps(out, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    for s in found:
        print(("FOUND   " if s["in_records"] else "MISSING ") + s["step"])
    print("raw integrity:", {k: v["ok"] for k, v in integrity.items()})
    print("digest chain equal:", [d["all_equal"] for d in digests])
    if repro:
        print("summary reproduction: full ->", repro["summary_full_concerns"], " damaged ->",
              repro["summary_damaged_concerns"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
