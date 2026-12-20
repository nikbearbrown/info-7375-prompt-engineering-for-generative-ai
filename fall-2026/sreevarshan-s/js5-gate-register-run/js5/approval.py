"""Approval records and their validation (APPROVAL.md 2.3, 5.2, 10, 14 C3-C7).

validate() checks rules 0-15 and returns a verdict; it never writes anything. Only a verdict
with effective == "approve" authorizes the one allowed action (a local shortlist write),
and only js5.supervised_run acts on it.

make_test_record() builds a synthetic TEST record (fixture: true, reviewer
TEST-FIXTURE-NOT-A-HUMAN). It exists for tests and labelled demonstrations; such a record
can never validate in production (rules 4, 5, 6).
"""
from __future__ import annotations

import copy
from pathlib import Path

from js5 import canonical, evidence, gate

REAL_APPROVER = gate.REAL_APPROVER
TEST_APPROVER = gate.TEST_APPROVER
TTY_RECORDER = "js5.approve (tty)"
TEST_RECORDER = "TEST fixture (not a human)"
DECISIONS = ("approve", "refuse", "defer", "escalate")
FORBIDDEN_REVIEWERS = {"", "claude", "agent", "system", "test", "fixture", "ai", "script", "bot"}
RECORD_TYPES = {
    "fingerprint": str, "decision": str, "reviewer": str, "approved_at": str, "expires_at": str,
    "source_snapshot": dict, "postings": list, "acknowledged_flags": dict, "question": (str, type(None)),
    "recorded_by": str, "fixture": bool,
}
RULES = {
    0: "record and proposal are well-formed",
    1: "record fingerprint equals the fingerprint recomputed from the proposal",
    2: "source files and APPROVAL.md have the sha256 named in the proposal",
    3: "approved within [created_at, expires_at) and run before expires_at",
    4: "reviewer is the proposal's only approver, and that approver is allowed in this mode",
    5: "recorded by the TTY approval CLI (production) or labelled as a test fixture (test mode)",
    6: "fixture flag matches the mode",
    7: "at most 10 postings",
    8: "every proposed posting still reaches propose, with the same flags, when re-checked",
    9: "every flag on every posting is acknowledged, and nothing else",
    10: "no other record for this fingerprint has a different decision",
    11: "decision is approve, refuse, defer or escalate (escalate needs a question)",
    12: "record's expires_at, source_snapshot and posting list equal the proposal's",
    13: "liveness evidence is fresh when the run starts",
    14: "this fingerprint has not already been executed",
    15: "every posting's action is shortlist_for_manual_review",
    16: ("authenticity: a production record authorizes only if human authorship can be established; no such "
         "proof is implemented, so production records never authorize (NARROW, APPROVAL.md C22). This is a "
         "fail-closed refusal, not human authentication"),
}
AUTHENTICITY_REFUSAL = ("production record authenticity cannot be established: the code cannot tell a record "
                        "written by the author from one written by any other process (review finding R1), so "
                        "under the author's NARROW decision no production record authorizes any action")
AUTHENTICITY_TEST = "test mode: TEST fixture, not a human authorization; acts only on TEST folders"


def key(board: str, pid: str) -> str:
    return f"{board}:{pid}"


def scope(proposal: dict) -> list[list[str]]:
    return sorted([q["board"], q["id"]] for q in proposal["postings"])


def make_test_record(proposal: dict, *, approved_at: str, decision: str = "approve",
                     acknowledge: dict | None = None, question: str | None = None) -> dict:
    """A synthetic TEST approval record. Never a real approval; refused in production."""
    acks = acknowledge if acknowledge is not None else \
        {key(q["board"], q["id"]): sorted(q["flags"]) for q in proposal["postings"]}
    return {
        "_comment": "TEST FIXTURE: synthetic approval record, not a human approval",
        "fingerprint": proposal["fingerprint"], "decision": decision,
        "reviewer": TEST_APPROVER, "approved_at": approved_at,
        "expires_at": proposal["expires_at"],
        "source_snapshot": copy.deepcopy(proposal["source_snapshot"]),
        "postings": scope(proposal),
        "acknowledged_flags": copy.deepcopy(acks), "question": question,
        "recorded_by": TEST_RECORDER, "fixture": True,
    }


def _record_problem(rec) -> str | None:
    if not isinstance(rec, dict):
        return "record is not a JSON object"
    fields = {k for k in rec if not k.startswith("_")}
    if fields != set(RECORD_TYPES):
        return f"record fields differ: missing {sorted(set(RECORD_TYPES) - fields)}, unknown {sorted(fields - set(RECORD_TYPES))}"
    for f, t in RECORD_TYPES.items():
        if not isinstance(rec[f], t) or (t is str and isinstance(rec[f], bool)):
            return f"record field {f} has type {type(rec[f]).__name__}"
    for f in ("approved_at", "expires_at"):
        if not canonical.is_utc_time(rec[f]):
            return f"record field {f} is not YYYY-MM-DDTHH:MM:SSZ"
    if not all(isinstance(x, list) and len(x) == 2 and all(isinstance(s, str) for s in x) for x in rec["postings"]):
        return "record postings must be [board, id] pairs"
    if not all(isinstance(v, list) and all(isinstance(s, str) for s in v) for v in rec["acknowledged_flags"].values()):
        return "acknowledged_flags values must be lists of flag names"
    return None


def validate(proposal: dict, record, *, now: str, root: Path, spec_path: Path, test_mode: bool,
             audit_lines=(), sibling_records=(), recheck=None) -> dict:
    """Check rules 0-15. Returns {effective, authorized, failed, rules, ...}. Writes nothing."""
    rules: dict[int, tuple[bool, str]] = {}
    out = {"mode": "test" if test_mode else "production", "clock": now, "rules": {}, "failed": [],
           "stored_fingerprint": proposal.get("fingerprint") if isinstance(proposal, dict) else None,
           "record_fingerprint": record.get("fingerprint") if isinstance(record, dict) else None,
           "recomputed_fingerprint": None, "decision": None}

    def finish(effective):
        out["rules"] = {str(n): {"pass": ok, "detail": d, "rule": RULES[n]} for n, (ok, d) in sorted(rules.items())}
        out["failed"] = sorted(n for n, (ok, _) in rules.items() if not ok)
        if out["failed"]:
            effective = "refused_by_gate"
        out["effective"] = effective
        out["authorized"] = effective == "approve"
        return out

    # Rule 15 is checked first on the raw proposal, so a widened action is named as such.
    posts = proposal.get("postings") if isinstance(proposal, dict) else None
    if isinstance(posts, list):
        bad = [q.get("action") for q in posts if isinstance(q, dict) and q.get("action") != gate.ACTION]
        rules[15] = (not bad, f"actions not allowed: {bad}" if bad else "only shortlist_for_manual_review")

    try:
        recomputed = canonical.fingerprint(proposal)
        out["recomputed_fingerprint"] = recomputed
        norm = canonical.normalized(proposal)
    except canonical.ProposalFormatError as exc:
        if 15 not in rules or rules[15][0]:
            rules[0] = (False, f"proposal: {exc}")
        return finish("refused_by_gate")

    if record is None:
        return finish("defer")
    problem = _record_problem(record)
    if problem:
        rules[0] = (False, problem)
        return finish("refused_by_gate")
    rules[0] = (True, "well-formed")
    out["decision"] = record["decision"]

    # 1
    stored = proposal.get("fingerprint")
    rules[1] = (record["fingerprint"] == recomputed and stored == recomputed,
                f"record {record['fingerprint']}, stored {stored}, recomputed {recomputed}")
    # 2
    problems = []
    for rel, sha in sorted(norm["source_snapshot"]["files"].items()):
        path = Path(root) / rel
        if not path.is_file():
            problems.append(f"{rel} missing")
        elif canonical.sha256_file(path) != sha:
            problems.append(f"{rel} sha256 differs")
    if not Path(spec_path).is_file() or canonical.sha256_file(spec_path) != norm["spec_sha256"]:
        problems.append("APPROVAL.md sha256 differs from spec_sha256")
    rules[2] = (not problems, "; ".join(problems) or "all source hashes match")
    # 3
    t = canonical.parse_time
    created, expires = t(norm["created_at"]), t(norm["expires_at"])
    approved, run_at = t(record["approved_at"]), t(now)
    ok3 = created <= approved < expires and run_at < expires
    rules[3] = (ok3, f"created {norm['created_at']}, approved {record['approved_at']}, "
                     f"expires {norm['expires_at']}, run {now}")
    # 4
    expected = TEST_APPROVER if test_mode else REAL_APPROVER
    ok4 = (norm["approvers"] == [expected] and record["reviewer"] == expected
           and (test_mode or record["reviewer"].strip().lower() not in FORBIDDEN_REVIEWERS))
    rules[4] = (ok4, f"approvers {norm['approvers']}, reviewer {record['reviewer']!r}, mode expects {expected!r}")
    # 5
    want5 = TEST_RECORDER if test_mode else TTY_RECORDER
    rules[5] = (record["recorded_by"] == want5, f"recorded_by {record['recorded_by']!r}, mode expects {want5!r}")
    # 6
    rules[6] = (record["fixture"] is test_mode, f"fixture {record['fixture']}, mode {'test' if test_mode else 'production'}")
    # 7
    rules[7] = (len(norm["postings"]) <= gate.BUDGET, f"{len(norm['postings'])} postings")
    # 8
    try:
        if recheck is None:
            # Re-check against the liveness file the proposal itself names (review finding R3).
            fixed = set(evidence.SOURCE_FILES) - {evidence.LIVENESS}
            live = sorted(set(norm["source_snapshot"]["files"]) - fixed)
            if len(live) != 1:
                raise ValueError(f"proposal must name exactly one liveness file, names {live}")
            snap = evidence.load_snapshot(Path(root), live[0])
            current = {(r["board"], r["id"]): r for r in gate.evaluate_all(snap, now)}
        else:
            current = recheck(now)
        bad8 = []
        for q in norm["postings"]:
            r = current.get((q["board"], q["id"]))
            if r is None or r["outcome"] != "propose" or sorted(r["flags"]) != q["flags"]:
                bad8.append(f"{q['board']}:{q['id']} -> {None if r is None else (r['outcome'], r['reason'])}")
        rules[8] = (not bad8, "; ".join(bad8) or "all still propose")
    except Exception as exc:  # unreadable evidence never authorizes
        rules[8] = (False, f"re-check failed: {exc}")
    # 9
    acks = record["acknowledged_flags"]
    want = {key(q["board"], q["id"]): q["flags"] for q in norm["postings"]}
    bad9 = [k for k in sorted(set(want) | set(acks)) if sorted(acks.get(k, [])) != want.get(k, [])]
    rules[9] = (not bad9, f"acknowledgements differ for {bad9}" if bad9 else "all flags acknowledged")
    # 10
    others = [s.get("decision") for s in sibling_records
              if isinstance(s, dict) and s.get("fingerprint") == record["fingerprint"]]
    rules[10] = (all(d == record["decision"] for d in others), f"other decisions {others}")
    # 11
    d = record["decision"]
    ok11 = d in DECISIONS and (d != "escalate" or bool((record["question"] or "").strip()))
    rules[11] = (ok11, f"decision {d!r}")
    # 12
    diff = [f for f, a_, b_ in (("expires_at", record["expires_at"], norm["expires_at"]),
                                ("source_snapshot", record["source_snapshot"], norm["source_snapshot"]),
                                ("postings", sorted(record["postings"]), scope(norm)))
            if a_ != b_]
    rules[12] = (not diff, f"differs: {diff}" if diff else "record scope equals proposal")
    # 13
    fresh = gate.is_fresh(norm["source_snapshot"]["liveness_started_at"], now)
    rules[13] = (fresh, f"evidence {norm['source_snapshot']['liveness_started_at']}, run {now}")
    # 14
    # "executing" (an intent line written before the shortlist) and shortlist entries count too (R4).
    done = [x for x in audit_lines if isinstance(x, dict) and x.get("event") in ("executed", "executing")
            and x.get("recomputed_fingerprint") == recomputed]
    rules[14] = (not done, f"already executed {len(done)} time(s)" if done else "not executed before")
    # 16 (C22): fail closed. Checked for every decision, so even "refuse" from an unverifiable file is
    # reported as refused_by_gate; nothing is ever written for a production record.
    rules[16] = (True, AUTHENTICITY_TEST) if test_mode else (False, AUTHENTICITY_REFUSAL)
    return finish(d)
