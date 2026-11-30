"""PLAN.md section 3: the condition on every edge, as code. Each function
either returns what the next step needs or raises EdgeFailed naming the edge.
A stranger can run the same checks against the files on disk."""
import json
from pathlib import Path

from js4 import deps, postings

ALLOWED_EXITS = ("finished", "incomplete", "budget-exhausted")


class EdgeFailed(Exception):
    def __init__(self, edge, reason):
        super().__init__(f"edge {edge}: {reason}")
        self.edge, self.reason = edge, reason


def s1_to_s2(report_path, evidence_root):
    edge = "S1->S2"
    p = Path(report_path)
    if not p.exists():
        raise EdgeFailed(edge, f"{p} does not exist")
    try:
        rep = json.loads(p.read_text())
    except ValueError as e:
        raise EdgeFailed(edge, f"{p} is not valid JSON: {e}") from None
    if rep.get("exit") not in ALLOWED_EXITS:
        raise EdgeFailed(edge, f"run exit is {rep.get('exit')!r}, not one of {ALLOWED_EXITS}")
    if not any(b.get("board_status") == "ok" for b in rep.get("boards", {}).values()):
        raise EdgeFailed(edge, "no board has board_status 'ok'")
    try:
        loaded = postings.load_run(p, evidence_root)  # JS3's CountMismatch check is inside
    except Exception as e:
        raise EdgeFailed(edge, f"evidence unreadable or count mismatch: {type(e).__name__}: {e}") from None
    if not loaded[1]:
        raise EdgeFailed(edge, "postings list is empty")
    return loaded


def evidence_unchanged(edge, evidence_root, hashes):
    for rel, h in hashes.items():
        now = postings.sha256(Path(evidence_root) / rel)
        if now != h:
            raise EdgeFailed(edge, f"{rel} changed since S2 read it ({h[:12]} -> {now[:12]})")


def s2_out(filter_record, n_postings):
    edge = "S2->S3/S4/S6"
    s = filter_record["summary"]
    if s["relevant"] + s["rejected"] + s["insufficient_data"] != s["total"]:
        raise EdgeFailed(edge, f"buckets do not sum to total: {s}")
    if s["total"] != n_postings:
        raise EdgeFailed(edge, f"filter total {s['total']} != {n_postings} postings loaded")
    if filter_record["filter_version"] != deps.js3("filter_v110").VERSION:
        raise EdgeFailed(edge, f"filter_version {filter_record['filter_version']!r} is not js3.filter_v110's")


def memory_to_s3(version, data):
    edge = "memory v->S3"
    if version == 0 and data is None:
        return
    if not isinstance(version, int) or version < 1 or data.get("version") != version:
        raise EdgeFailed(edge, f"memory version {version!r} invalid")


ALLOWED = {"live": {"live", "gone", "cannot_verify"}, "new": {"baseline", "supported", "contradicted"},
           "location": {"supported", "insufficient"}, "work_authorization": {"mentioned", "not_mentioned"},
           "pay": {"supported", "mismatch", "insufficient", "no_pay_claim"}}


def s3_to_s5(checks_record, by_key):
    edge = "S3->S5"
    if not isinstance(checks_record.get("memory_version_read"), int):
        raise EdgeFailed(edge, "checks record has no memory_version_read")
    grounding = deps.js3("grounding")
    for r in checks_record["rows"]:
        if r["result"] not in ALLOWED[r["check"]]:
            raise EdgeFailed(edge, f"row {r['check']} {r['board']}:{r['id']} has result {r['result']!r}")
        if r["check"] == "location" and r["result"] == "supported" and r["field"] in ("title", "content"):
            g = grounding.label_claim(by_key[(r["board"], r["id"])], {"claim": "x", "quote": r["quote_found"]})
            if g["label"] != "supported":
                raise EdgeFailed(edge, f"location row {r['board']}:{r['id']} 'supported' but grounding disagrees")


def s5_done(version_read, version_written, data, unsourced):
    edge = "S5 done"
    if version_written != version_read + 1 or data.get("version") != version_written:
        raise EdgeFailed(edge, f"memory version {data.get('version')} is not {version_read} + 1")
    if unsourced:
        raise EdgeFailed(edge, f"{len(unsourced)} fact(s) without a full source, e.g. {unsourced[:3]}")
