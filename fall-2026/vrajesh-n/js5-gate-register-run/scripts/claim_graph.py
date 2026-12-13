"""Recompute every claim in REPORT.md from the saved records and write claim-graph.md.

    python scripts/claim_graph.py claim-graph.md

A claim with no record, or whose record does not say what the claim says, is marked UNSUPPORTED. Exit code 1 if any claim in
REPORT.md is unsupported, or if REPORT.md and the graph disagree about which claims exist.
"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def J(rel):
    return json.loads((ROOT / rel).read_text(encoding="utf-8"))


def T(rel):
    return (ROOT / rel).read_text(encoding="utf-8")


def c1():
    r = J("proposals/proposal-2026-12-05.json")["report"]
    return (r["evaluated"], r["skipped"]) == (2936, 2860) and abs(r["skip_rate"] - 0.9741) < 0.0005


def c2():
    r = J("proposals/proposal-2026-12-05.json")["report"]
    return (r["kept"], r["reviewed"], len(r["not_reviewed"])) == (76, 10, 66)


def c3():
    rows = [r for r in J("results/eval-results.json") if r["group"] != "G"]
    return len(rows) == 44 and sum(r["rule_says"] == "skip" for r in rows) == 34


def c4():
    g = [r for r in J("results/eval-results.json") if r["group"] == "G"]
    return len(g) == 6 and all(r["final"] == "keep" for r in g)


def c5():
    e = [r for r in J("results/eval-results.json") if r["group"] == "E"]
    return len(e) == 6 and all(r["final"] == "keep" for r in e)


def c6():
    t = T("controlled-failure/failure-record.txt")
    return all(s in t for s in ("4. Gate answer: REFUSED", "the OLD approval against the new proposal: REFUSED", "APPROVED", "STAND-IN"))


def c7():
    return "{'not-rechecked': 2, 'live': 8}" in T("results/live-recheck-real-shortlist.txt")


def c8():
    t = T("review/8-green-after-audit.txt")
    return "Ran 48 tests" in t and t.rstrip().endswith("OK")


def c9():
    return "24 of 24 mutations caught" in T("review/5-mutation-checks.txt")


def c13():
    t = T("review/8-green-after-audit.txt")
    names = ("test_a_snapshot_older_than_the_limit", "test_scope_day_must_match", "test_an_expiry_further_out_than_the_limit")
    return all(re.search(n + r".*\.\.\. ok", t) for n in names) and '"max_snapshot_age_days": 14' in T("gate/limits.json")


def c14():
    rows = [r for r in J("results/eval-results.json") if r["group"] in "ABCDEF"]
    fooled = [r["id"] for r in rows if r["final"] == "keep"]
    return len(rows) == 44 and len(fooled) == 10 and "B-06" in fooled


def c11():
    return "2 to 4" in T("controlled-failure/PREDICTION.md") and "dead postings found: 1 of 10" in T("controlled-failure/failure-record.txt")


def c12():
    t = T("review/8-green-after-audit.txt")
    return all(re.search(name + r".*\.\.\. ok", t) for name in ("test_changing_one_posting_changes_the_fingerprint", "test_one_posting_changed_after_the_yes_is_refused"))


CLAIMS = [
    ("C1", "97.4% skip rate on the live-day listings (2,860 of 2,936)", ["proposals/proposal-2026-12-05.json (report)", "results/run-1-propose-console.txt"], c1),
    ("C2", "76 kept, 10 reviewed, 66 not reviewed", ["proposals/proposal-2026-12-05.json (report)"], c2),
    ("C3", "trap skip rate 34 of 44 (77.3%), rule alone", ["results/eval-results.json", "results/eval-results.md", "eval/predictions.md (written first)"], c3),
    ("C4", "6 of 6 controls kept", ["results/eval-results.json"], c4),
    ("C5", "6 of 6 group-E postings kept (agent fooled)", ["results/eval-results.json", "eval/skip-set.json (evidence quotes)"], c5),
    ("C6", "gate REFUSED the stale shortlist, the old approval did not cover the recovery, a new approval and recheck gave APPROVED (stand-in approvals)",
     ["controlled-failure/failure-record.txt", "controlled-failure/trigger.py"], c6),
    ("C7", "8 of 10 real shortlist items live on 2026-12-13, 2 not rechecked", ["results/live-recheck-real-shortlist.txt"], c7),
    ("C8", "48 gate tests pass", ["review/8-green-after-audit.txt", "tests/test_gate.py"], c8),
    ("C9", "24 of 24 mutations caught", ["review/5-mutation-checks.txt", "scripts/mutation_check.py"], c9),
    ("C11", "the predicted 2 to 4 dead postings was wrong: 1 found", ["controlled-failure/PREDICTION.md", "controlled-failure/failure-record.txt"], c11),
    ("C12", "one changed posting changes the fingerprint and voids the approval", ["review/8-green-after-audit.txt", "tests/test_gate.py"], c12),
    ("C13", "after the review, the gate refuses listings older than 14 days, a scope.day that does not match its sources, and an expiry beyond 24 hours", ["review/8-green-after-audit.txt", "gate/limits.json"], c13),
    ("C14", "10 of 44 traps fooled the rule (B-06, group E, three fictional phrasings), not only the 6 in group E", ["results/eval-results.json"], c14),
    ("O1", "REMOVED: 'every shortlisted job is live'", [], None),
]


def main(out):
    report = T("REPORT.md")
    in_report = set(re.findall(r"\[(C\d+)\]", report))
    lines = ["# Claim-to-evidence graph", "", "Recomputed by `python scripts/claim_graph.py claim-graph.md`. A claim is SUPPORTED only if a record exists and its recomputed value matches.", "",
             "| Claim | Says | Records | Result |", "|---|---|---|---|"]
    bad = 0
    ids = set()
    for cid, text, recs, fn in CLAIMS:
        ids.add(cid)
        if fn is None:
            status = "UNSUPPORTED (no record; removed from REPORT.md, see claims/removed-orphan.md)"
        else:
            try:
                ok = fn()
            except Exception as e:   # a missing or malformed record is an unsupported claim, not a crash
                ok, status = False, f"UNSUPPORTED ({type(e).__name__})"
            else:
                status = "SUPPORTED" if ok else "UNSUPPORTED (record does not say this)"
            if cid in in_report and not ok:
                bad += 1
        lines.append(f"| {cid} | {text} | {'<br>'.join('`' + r + '`' for r in recs) or '(none)'} | {status} |")
    orphans_in_report = in_report - {c for c in ids if not c.startswith('O')}
    missing_in_graph = [c for c in in_report if c not in ids]
    unused = sorted(c for c in ids if not c.startswith("O") and c not in in_report)
    lines += ["", f"Claims in REPORT.md: {len(in_report)}. Unsupported among them: {bad}. In REPORT.md but not in the graph: {missing_in_graph or 'none'}. In the graph but not in REPORT.md: {unused or 'none'}.",
              "`O1` is shown on purpose: it is the claim with no record that was removed."]
    Path(out).write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))
    return 1 if bad or missing_in_graph or orphans_in_report else 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1]))
