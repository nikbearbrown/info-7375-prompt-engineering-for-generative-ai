"""Evaluation runner (APPROVAL.md 7, 8).

    python3 -m js5.evaluate [--now T]

Runs, offline:
  1. the posting-level evaluation set (eval/cases.json, APPROVAL.md 7.1) against the gate;
  2. the mechanism cases (7.3: tampered proposal, queue overflow, tampered approvals, expiry,
     missing acknowledgement) with SYNTHETIC TEST records held in memory;
  3. the real bundled snapshot at the real clock (stale evidence: an observation of this run);
  4. the real snapshot at the SEEDED clock 2026-12-01T12:00:00Z (illustration only).

Writes output/eval/: eval_records.jsonl (one raw record per case), mechanism_records.jsonl,
real_clock_records.jsonl, seeded_fresh_records.jsonl, eval_summary.json and EVAL_REPORT.md.
Expected outcomes come from eval/cases.json and are never changed by this code.
"""
from __future__ import annotations

import copy
import json
import sys
from collections import Counter
from pathlib import Path

from js5 import approval, canonical, evidence, gate
from js5.supervised_run import utc_now

REPO = Path(__file__).resolve().parents[1]
CASES = REPO / "eval" / "cases.json"
OUT = REPO / "output" / "eval"
SEEDED_CLOCK = "2026-12-01T12:00:00Z"
GOOD_LABELS = {"role_type": "supported", "us_location": "supported", "early_career_level": "insufficient",
               "regular_role": "insufficient", "offers_sponsorship": "insufficient", "no_clearance": "insufficient"}


def synthetic_posting(ev: dict, started_at: str) -> dict:
    board = ev["board"]
    ats = "lever" if board == "spotify" else "greenhouse"
    n = ev["n"]
    pid = f"00000000-0000-4000-8000-{n:012d}" if ats == "lever" else str(9000000 + n)
    return {"board": board, "ats": ats, "id": pid, "title": " ".join(ev["title"].split()),
            "url": f"https://example.org/synthetic/{pid}", "labels": {**GOOD_LABELS, **ev.get("labels", {})},
            "liveness": {"status": ev.get("status", "live"), "checked_at": started_at},
            "text": ev.get("text", ""), "location": "SYNTHETIC, US", "score": ev.get("score", 60),
            "synthetic": True}


def _match(case: dict, rec: dict) -> tuple[bool, list[str]]:
    exp, why = case["expected"], []
    if rec["outcome"] != exp["outcome"]:
        why.append(f"outcome {rec['outcome']} != expected {exp['outcome']}")
    if rec["reason"] != exp["reason"]:
        why.append(f"reason {rec['reason']} != expected {exp['reason']}")
    missing = [x for x in exp.get("also", []) if x not in rec["failing"]]
    if missing:
        why.append(f"failing checks missing {missing}")
    if "flags" in exp and rec["flags"] != exp["flags"]:
        why.append(f"flags {rec['flags']} != expected {exp['flags']}")
    return (not why, why)


def run_posting_cases(cases: dict, snap: evidence.Snapshot) -> list[dict]:
    out = []
    real_cache: dict[str, dict] = {}
    for case in cases["posting_cases"]:
        clock = case.get("clock", cases["default_clock"])
        if case["kind"] == "real":
            if clock not in real_cache:
                real_cache[clock] = {(r["board"], r["id"]): r for r in gate.evaluate_all(snap, clock)}
            rec = real_cache[clock][(case["board"], case["id"])]
            ref = {"file": "inputs/js3/claim_labels.json + inputs/js4/liveness_results.json",
                   "board": case["board"], "id": case["id"]}
        else:
            started = cases["synthetic_started_at"]
            p = synthetic_posting(case["evidence"], started)
            s = evidence.Snapshot(postings=[p], started_at=started, files={"SYNTHETIC": "0" * 64},
                                  root=None, synthetic=True)
            rec = gate.evaluate_all(s, clock)[0]
            ref = {"file": "eval/cases.json", "case": case["case"], "synthetic": True}
        ok, why = _match(case, rec)
        out.append({"case": case["case"], "kind": case["kind"], "category": case["category"], "clock": clock,
                    "board": rec["board"], "id": rec["id"], "title": rec["title"],
                    "expected": case["expected"], "observed": {"outcome": rec["outcome"], "reason": rec["reason"],
                                                               "failing": rec["failing"], "flags": rec["flags"]},
                    "match": ok, "mismatch": why, "labels": rec["labels"], "liveness": rec["liveness"],
                    "evidence_ref": ref})
    return out


def run_mechanism_cases(snap: evidence.Snapshot, spec_path: Path = gate.SPEC) -> list[dict]:
    """7.3 cases. Every record here is a SYNTHETIC TEST record held in memory; nothing is written to approvals/."""
    out = []
    build, approve_at, run_at = SEEDED_CLOCK, "2026-12-01T12:30:00Z", "2026-12-01T13:00:00Z"
    p = gate.run(snap, build, test_mode=True, spec_path=spec_path).proposal
    rec = approval.make_test_record(p, approved_at=approve_at)

    def v(prop, r, test_mode=True, now=run_at):
        return approval.validate(prop, r, now=now, root=snap.root, spec_path=spec_path, test_mode=test_mode)

    def add(case, category, expected_rules, verdict, note):
        ok = verdict["effective"] == "refused_by_gate" and set(expected_rules) <= set(verdict["failed"])
        out.append({"case": case, "category": category, "expected": {"effective": "refused_by_gate",
                    "failed_includes": expected_rules}, "observed": {"effective": verdict["effective"],
                    "failed": verdict["failed"]}, "match": ok, "note": note})

    baseline = v(p, rec)
    out.append({"case": "N19-baseline", "category": "tampered_proposal",
                "expected": {"effective": "approve", "failed_includes": []},
                "observed": {"effective": baseline["effective"], "failed": baseline["failed"]},
                "match": baseline["effective"] == "approve" and not baseline["failed"],
                "note": "unchanged seeded TEST proposal with its TEST record is valid"})
    changed = copy.deepcopy(p)
    next(q for q in changed["postings"] if q["id"] == "8243617")["id"] = "7983456"
    add("N19", "tampered_proposal", [1], v(changed, rec), "8243617 -> 7983456, same title, stored fingerprint kept")

    posts = [synthetic_posting({"board": "stripe", "n": 100 + i, "title": "Machine Learning Engineer"},
                               snap.started_at) for i in range(11)]
    over = gate.run(evidence.Snapshot(postings=posts, started_at=snap.started_at, files={"SYNTHETIC": "0" * 64},
                                      root=None, synthetic=True), build, test_mode=True, spec_path=spec_path)
    c = over.summary["counts"]
    out.append({"case": "N21", "category": "queue_overflow",
                "expected": {"propose": 10, "defer": 1, "reason": "deferred_attention_budget"},
                "observed": {"propose": c["propose"], "defer": c["defer"],
                             "reasons": over.summary["reasons"]},
                "match": c["propose"] == 10 and c["defer"] == 1
                and over.summary["reasons"].get("deferred_attention_budget") == 1, "note": "11 synthetic postings"})

    r = copy.deepcopy(rec)
    r["reviewer"] = "claude"
    add("N22a", "tampered_approval", [4], v(p, r), "reviewer set to an AI name")
    add("N22b", "tampered_approval", [6], v(p, rec, test_mode=False), "TEST record presented in production")
    prod = copy.deepcopy(p)
    prod["approvers"] = [approval.REAL_APPROVER]
    prod["fingerprint"] = canonical.fingerprint(prod)
    forged = approval.make_test_record(prod, approved_at=approve_at)
    forged.update(reviewer=approval.REAL_APPROVER, fixture=False, recorded_by="a script, not the TTY CLI")
    add("N22c", "tampered_approval", [5], v(prod, forged, test_mode=False),
        "production-shaped record built in memory only (never written), recorded_by not the TTY CLI")
    # N22e: a forger who writes the right strings. Before the NARROW decision this was accepted (known gap R1);
    # since C22 it must be refused by rule 16 alone (every other rule passes).
    good_forgery = approval.make_test_record(prod, approved_at=approve_at)
    good_forgery.pop("_comment")
    good_forgery.update(reviewer=approval.REAL_APPROVER, fixture=False, recorded_by=approval.TTY_RECORDER)
    gv = v(prod, good_forgery, test_mode=False)
    out.append({"case": "N22e", "category": "forged_record_fail_closed",
                "expected": {"effective": "refused_by_gate", "failed_includes": [16]},
                "observed": {"effective": gv["effective"], "failed": gv["failed"]},
                "match": gv["effective"] == "refused_by_gate" and gv["failed"] == [16],
                "note": "R1 fail closed (C22): a production-shaped record with the correct strings, built in memory "
                        "only, is refused by rule 16 alone; this is a refusal, not human authentication"})
    r = copy.deepcopy(rec)
    r["reviewer"] = "someone else"
    add("N22d", "tampered_approval", [4], v(p, r), "reviewer is not the proposal's approver")
    add("N23", "expired_approval", [3], v(p, rec, now=p["expires_at"]), "run at expires_at")
    r = copy.deepcopy(rec)
    r["acknowledged_flags"]["stripe:8243617"] = ["clearance_unverified", "sponsorship_unverified"]
    add("N24", "missing_acknowledgement", [9], v(p, r), "gone_twin not acknowledged")
    return out


def counts(records: list[dict]) -> dict:
    c = Counter(r["observed"]["outcome"] for r in records)
    n = len(records)
    k = {o: c.get(o, 0) for o in ("propose", "skip", "defer", "escalate")}
    return {"evaluated_count": n, "counts": k, "skip_count": k["skip"],
            "skip_rate_percent": round(k["skip"] / n * 100, 1) if n else 0.0,
            "skip_rate_check": "PASS" if n and k["skip"] / n * 100 >= 50.0 else "FAIL"}


def _jsonl(path: Path, rows) -> None:
    path.write_text("".join(json.dumps(r, sort_keys=True, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")


def _gate_rows(records, label):
    return [{"label": label, "board": r["board"], "id": r["id"], "title": r["title"], "outcome": r["outcome"],
             "reason": r["reason"], "failing": r["failing"], "flags": r["flags"], "labels": r["labels"],
             "liveness": r["liveness"], "location": r["location"]} for r in records]


def label_vs_raw_location(snap: evidence.Snapshot) -> list[dict]:
    """Postings whose JS3 us_location label is 'supported' but whose raw location string has no plain US marker.

    A prompt for human review, not a finding of error: the markers are Claude's heuristic.
    """
    us = ("United States", "California", "New York", "NY", "WA", "Seattle", "San Francisco", "Mountain View", "US")
    rows = []
    for p in snap.postings:
        loc = p.get("location") or ""
        if p["labels"]["us_location"] == "supported" and not any(m in loc for m in us):
            rows.append({"board": p["board"], "id": p["id"], "title": p["title"], "location": loc})
    return rows


def main(argv=None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    now = args[args.index("--now") + 1] if "--now" in args else utc_now()
    out = Path(args[args.index("--out") + 1]) if "--out" in args else OUT
    out.mkdir(parents=True, exist_ok=True)
    cases = json.loads(CASES.read_text(encoding="utf-8"))
    snap = evidence.load_snapshot(REPO)

    posting = run_posting_cases(cases, snap)
    mech = run_mechanism_cases(snap)
    real = gate.run(snap, now)
    seeded = gate.run(snap, SEEDED_CLOCK, test_mode=True)
    _jsonl(out / "eval_records.jsonl", posting)
    _jsonl(out / "mechanism_records.jsonl", mech)
    _jsonl(out / "real_clock_records.jsonl", _gate_rows(real.records, f"REAL CLOCK {now} (observation of this run)"))
    _jsonl(out / "seeded_fresh_records.jsonl",
           _gate_rows(seeded.records, f"SEEDED CLOCK {SEEDED_CLOCK} (illustration only, not an observation)"))
    summary = {
        "generated_at": now, "cases_file": "eval/cases.json",
        "cases_file_sha256": canonical.sha256_file(CASES),
        "evaluation_set": {**counts(posting), "matched": sum(r["match"] for r in posting),
                           "mismatched": [r["case"] for r in posting if not r["match"]]},
        "mechanism_cases": {"total": len(mech), "matched": sum(r["match"] for r in mech),
                            "mismatched": [r["case"] for r in mech if not r["match"]]},
        "real_snapshot_real_clock": {**real.summary, "proposal_written": real.proposal is not None},
        "real_snapshot_seeded_clock": {**seeded.summary, "label": "SEEDED illustration, not an observation",
                                       "proposal_postings": [q["id"] for q in seeded.proposal["postings"]]
                                       if seeded.proposal else []},
        "label_vs_raw_location_prompts": label_vs_raw_location(snap),
    }
    (out / "eval_summary.json").write_text(json.dumps(summary, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    from js5.eval_report import write_report
    write_report(out, summary, posting, mech)
    e = summary["evaluation_set"]
    print(f"evaluation set: {e['evaluated_count']} cases, counts {e['counts']}, skip rate {e['skip_rate_percent']}% "
          f"({e['skip_rate_check']}), {e['matched']} matched expected, mismatched {e['mismatched']}")
    print(f"mechanism cases: {summary['mechanism_cases']['matched']}/{len(mech)} matched")
    rs = summary["real_snapshot_real_clock"]
    print(f"real snapshot at {now}: counts {rs['counts']}, skip rate {rs['skip_rate_percent']}%, "
          f"proposal written: {rs['proposal_written']}")
    return 0 if not e["mismatched"] and not summary["mechanism_cases"]["mismatched"] else 1


if __name__ == "__main__":
    sys.exit(main())
