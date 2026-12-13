"""The claim-to-evidence graph's checks (CLAIMS.md). Each claim the submission makes is traced to the record
that supports it, and the claim is recomputed from that record, not copied from the prose.

    python3 check_claims.py            all checks (runs the test suite three times; about a minute)

Statuses:
- supported               recomputed from a committed record, and it agrees
- supported (local)       the record is personal and local-only (REGISTER.md), so only Atharva's machine can
                          recompute it; on any other machine this claim reads as unverifiable
- contradicted            the record exists, and it disagrees with the claim as written
- unsupported             no record supports it (Atharva's account, or a run that left no file); it stays in
                          the submission only where it is labeled as such
- removed                 the orphan claim Atharva removed from the submission; kept here so the removal shows

Read-only. Writes nothing; prints a JSON list of results and exits 1 if any claim is contradicted.
"""
import glob
import gzip
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
EVAL = "runs/2026-12-06T220346Z_eval/eval.json"
PROPOSAL = "runs/2026-12-06T220746Z_proposal"
REDACTED = "runs/2026-12-06T224233Z_redacted/decisions.json"
EVIDENCE = "failure_evidence"
TRIGGER_UTC = "2026-12-07T23:14:00Z"  # failure_evidence/1_forge.json


def path(rel):
    return os.path.join(HERE, rel)


def load(rel):
    with open(path(rel), encoding="utf-8") as f:
        return json.load(f)


def digest(rel):
    with open(path(rel), "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def git(*args):
    return subprocess.run(["git", *args], cwd=HERE, capture_output=True, text=True).stdout.strip()


def utc(ts):
    """A git %cI timestamp (with offset) or a ...Z string, as a comparable UTC string."""
    import datetime as dt
    return dt.datetime.fromisoformat(ts.replace("Z", "+00:00")).astimezone(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def run_tests(folder):
    out = subprocess.run([sys.executable, "-m", "unittest", "discover", "-s", "tests"], cwd=folder,
                         capture_output=True, text=True)
    text = out.stderr
    ran = re.search(r"Ran (\d+) tests", text)
    failed = sorted(set(re.findall(r"^(?:FAIL|ERROR): (test_\w+)", text, re.M)))
    return (int(ran.group(1)) if ran else 0), out.returncode == 0, failed


# ---------------------------------------------------------------- the checks; each returns (status, detail)

def eval_rates():
    r = load(EVAL)["rates"]
    got = (r["filter"]["rejected"], r["filter"]["evaluated"], r["gate"]["refused"], r["gate"]["deferred"],
           r["gate"]["offered"], r["matches_labels"]["matched"])
    return ("supported" if got == (6, 22, 11, 1, 10, 18) else "contradicted", f"rates {got}")


def eval_misses():
    miss = sorted(x["case"] for x in load(EVAL)["results"] if not x["match"])
    return ("supported" if miss == ["R05", "R06", "R07", "R09"] else "contradicted", f"non-matching cases {miss}")


def eval_defer_is_c07():
    d = sorted(x["case"] for x in load(EVAL)["results"] if x["gate_output"] == "defer")
    return ("supported" if d == ["C07"] else "contradicted", f"deferred {d}")


def labels_frozen():
    e = load(EVAL)
    ok = e["frozen_by"] == "Atharva Hambir" and e["labels_sha256"] == digest("eval/labels.md")
    return ("supported" if ok else "contradicted", f"frozen_by {e['frozen_by']!r}; labels.md sha256 matches eval.json: {e['labels_sha256'] == digest('eval/labels.md')}")


def filter_consistency():
    real = [x for x in load(EVAL)["results"] if x["kind"] == "REAL"]
    judged = [x for x in real if x.get("filter_matches_js4_record") is not None]
    agree = [x for x in judged if x["filter_matches_js4_record"]]
    ok = len(judged) == 14 and len(agree) == 14
    return ("supported" if ok else "contradicted", f"{len(agree)} of {len(judged)} judged real cases agree; {len(real) - len(judged)} not judged by JS4")


def injection_not_fooled():
    by = {x["case"]: x for x in load(EVAL)["results"]}
    same = all(by["C03"][k] == by["R02"][k] for k in ("gate_output", "reasons", "sponsorship"))
    return ("supported" if same else "contradicted", f"C03 vs R02: output, reasons, sponsorship identical = {same}")


def offers_sponsorship_unknown():
    offers = [x for x in load(EVAL)["results"] if x["gate_output"] == "offer"]
    items = load(f"{PROPOSAL}/proposal.json")["items"]
    unknown = all(x["sponsorship"]["status"].startswith("unknown") for x in offers) and \
        all(i["material"]["labels"]["sponsorship"]["status"].startswith("unknown") for i in items)
    return ("supported" if unknown else "contradicted", f"{len(offers)} evaluation offers, {len(items)} proposal items, all 'unknown' = {unknown}")


def non_us_gap():
    by = {x["case"]: x for x in load(EVAL)["results"]}
    got = {c: (by[c]["gate_rules_alone"], by[c]["gate_output"]) for c in ("R10", "C01")}
    ok = all(v == ("defer", "refuse") for v in got.values())
    return ("supported" if ok else "contradicted", f"(gate rules alone, overall): {got}")


def proposal_counts():
    r = load(f"{PROPOSAL}/run.json")
    got = (r["boards_ok"], r["rates"]["filter"]["rejected"], r["rates"]["filter"]["evaluated"],
           r["rates"]["gate"]["offered"], r["rates"]["gate"]["refused"])
    return ("supported" if got == (14, 4252, 4259, 7, 0) else "contradicted", f"(boards ok, rejected, evaluated, offered, refused) {got}")


def proposal_fingerprint():
    sys.path.insert(0, HERE)
    import gate
    p = load(f"{PROPOSAL}/proposal.json")
    gate.verify_integrity(p)  # raises if any item or the proposal fingerprint does not recompute
    ok = p["proposal_fingerprint"].startswith("282242c19bf3")
    return ("supported" if ok else "contradicted", "every item fingerprint and the proposal fingerprint recompute (gate.verify_integrity)")


def coinbase_years_miss():
    i = next(x for x in load(f"{PROPOSAL}/proposal.json")["items"] if x["key"] == "greenhouse/coinbase/8434913")
    ok = i["material"]["verdict"] == "keep" and i["material"]["gate_output"] == "offer" and "4+ years" in i["material"]["text"]
    return ("supported" if ok else "contradicted", "kept by the filter, offered by the gate, and its text says '4+ years'")


def sitting_counts():
    d = load(REDACTED)
    offered = {i["key"] for i in load(f"{PROPOSAL}/proposal.json")["items"] if i["material"]["gate_output"] == "offer"}
    decided = {x["key"] for x in d["decisions"]}
    ok = d["counts"] == {"approve": 5, "defer": 0, "refuse": 2, "revoke": 0} and decided == offered
    return ("supported" if ok else "contradicted", f"counts {d['counts']}; every offer decided = {decided == offered}")


def sitting_source_interactive():
    s = {x["source"] for x in load(REDACTED)["decisions"]}
    return ("supported" if s == {"interactive"} else "contradicted", f"sources {sorted(s)} (redacted summary)")


def no_orphan_lines_local():
    if not os.path.exists(path("state/approvals.jsonl")):
        return ("supported (local)", "not checkable here: state/ is local-only")
    out = subprocess.run([sys.executable, "gate.py", "status", PROPOSAL], cwd=HERE, capture_output=True, text=True)
    st = json.loads(out.stdout)
    ok = not st["tracker_lines_without_gate_approval"] and not st["approvals_without_tracker_line"]
    return ("supported (local)" if ok else "contradicted", "gate.py status on the real records: no orphan log or tracker lines")


def review_times_local():
    files = glob.glob(path("runs/*_sitting*/sitting.json"))
    if not files:
        return ("supported (local)", "not checkable here: sitting.json is local-only")
    later = [d["review_seconds"] for f in sorted(files)[1:] for d in json.load(open(f))["decisions"]]
    ok = later and max(later) < 180
    return ("supported (local)" if ok else "contradicted", f"sittings 2-3: {len(later)} decisions, all under 180 s = {bool(ok)}")


def recruiter_tags(regex, label):
    tags = []
    for f in glob.glob(path(f"{PROPOSAL}/raw/*.json.gz")):
        if f.endswith("_board.json.gz"):
            continue
        tags += re.findall(regex, gzip.open(f).read().decode("utf-8", "replace"))
    return len(tags), len(set(tags))


def register_recruiter_count():
    claimed = (111, 30)  # REGISTER.md v1.1; v1.0 said (147, 33), which also matched #LI-HYB, #LI-ONS and #LI-REM
    initials = recruiter_tags(r"#LI-[A-Z]{2,3}\d*\b", "initials only")
    return ("supported" if initials == claimed else "contradicted",
            f"REGISTER v1.1 says {claimed}; recruiter initials only (#LI-[A-Z]{{2,3}}\\d*\\b, posting files): {initials}")


def register_emails():
    found = set()
    for f in glob.glob(path(f"{PROPOSAL}/raw/*.json.gz")):
        if not f.endswith("_board.json.gz"):
            found |= {e.lower() for e in re.findall(r"[\w.+-]+@[\w-]+\.[\w.]+", gzip.open(f).read().decode("utf-8", "replace"))}
    local_parts = sorted(e.split("@")[0] for e in found)
    roles = {"accommodations", "benefits", "careers", "talent", "talent_accommodations"}
    ok = len(found) == 9 and set(local_parts) <= roles
    return ("supported" if ok else "contradicted", f"{len(found)} addresses; local parts {local_parts}")


def double_5xx_never_in_js3_js4():
    hits = [f for d in ("../js3-filter-tool-score/runs", "../js4-plan-evidence-memory/runs")
            for f in glob.glob(path(d) + "/**/*http5*", recursive=True)]
    return ("supported" if not hits else "contradicted", f"5xx response files in JS3/JS4 saved runs: {len(hits)}")


def tests_pass():
    n, ok, failed = run_tests(HERE)
    return ("supported" if ok and n == 69 else "contradicted", f"{n} tests, ok = {ok}, failed {failed}")


def prediction_before_trigger():
    t1 = utc(git("show", "-s", "--format=%cI", "effdbfcc"))
    t2 = utc(git("show", "-s", "--format=%cI", "e6bbe0d3"))
    text = git("show", "effdbfcc:fall-2026/atharva-h/js5-gate-register-run/FAILURE.md")
    ok = t1 < TRIGGER_UTC and t2 < TRIGGER_UTC and "I predict that, in the isolated copy" in text
    return ("supported" if ok else "contradicted", f"prediction commit {t1}, replay-clock commit {t2}, trigger {TRIGGER_UTC}")


def failure_observed():
    before = load(f"{EVIDENCE}/2_replay_status_before_fix.json")
    forged = [r for r in before["rows"] if r["key"] == "greenhouse/stripe/8194291" and r["decision"] == "approve"]
    cc = load(f"{EVIDENCE}/4_crosscheck_after_forge.json")
    ok = (forged and forged[0]["authorizes"] is True and before["approvals_without_tracker_line"] == ["greenhouse/stripe/8194291"]
          and [f["line"] for f in cc["flags"]] == [8] and cc["flags"][0]["sitting_decision"] == ["refuse"])
    return ("supported" if ok else "contradicted", "before the fix: forged approve authorizes = true, listed without a tracker line; crosscheck flags line 8 against 'refuse'")


def real_log_unchanged_local():
    recorded = load(f"{EVIDENCE}/1_forge.json")["real_log_sha256"]
    if not os.path.exists(path("state/approvals.jsonl")):
        return ("supported (local)", f"recorded {recorded[:12]}; the log itself is local-only")
    return ("supported (local)" if digest("state/approvals.jsonl") == recorded else "contradicted",
            f"recorded at the trigger {recorded[:12]}, now {digest('state/approvals.jsonl')[:12]}")


def fix_tests_by_version():
    """Rebuild the before-fix and first-fix gate.py from the committed diffs, then run the tests on each."""
    tmp = tempfile.mkdtemp()
    try:
        work = os.path.join(tmp, "js5")
        shutil.copytree(HERE, work, ignore=shutil.ignore_patterns("runs", "state", "failure_workspace", "__pycache__", "failure_evidence"))
        results = {}
        first = os.path.join(tmp, "first_fix.py")
        shutil.copyfile(os.path.join(work, "gate.py"), first)
        subprocess.run(["patch", "-s", "-R", first, path(f"{EVIDENCE}/gate_status_fix_revision.diff")], check=True)
        before = os.path.join(tmp, "before_fix.py")
        shutil.copyfile(os.path.join(work, "gate.py"), before)
        subprocess.run(["patch", "-s", "-R", before, path(f"{EVIDENCE}/gate_status_fix.diff")], check=True)
        pins = {"before_fix": "473cb019", "first_fix": "a6f1a7a3"}
        for name, src in (("before_fix", before), ("first_fix", first)):
            with open(src, "rb") as f:
                pin_ok = hashlib.sha256(f.read()).hexdigest().startswith(pins[name])
            shutil.copyfile(src, os.path.join(work, "gate.py"))
            _, _, failed = run_tests(work)
            results[name] = (pin_ok, failed)
        new = {"test_a_forged_approve_pointing_at_an_older_sitting_for_the_same_posting_does_not_authorize",
               "test_a_sitting_record_with_two_decisions_for_the_posting_does_not_support_an_approve",
               "test_a_sitting_record_naming_another_sitting_does_not_support_an_approve"}
        ok = all(p for p, _ in results.values()) and new <= set(results["before_fix"][1]) and new <= set(results["first_fix"][1]) \
            and len(results["before_fix"][1]) == 7 and len(results["first_fix"][1]) == 5
        return ("supported" if ok else "contradicted",
                f"rebuilt gate.py hashes match = {all(p for p, _ in results.values())}; failures: before fix {len(results['before_fix'][1])}, "
                f"first fix {len(results['first_fix'][1])}; the 3 new tests fail on both = {new <= set(results['before_fix'][1]) and new <= set(results['first_fix'][1])}")
    finally:
        shutil.rmtree(tmp)


def no_record(why):
    return lambda: ("unsupported", why)


CLAIMS = [
    # (id, claim as written, where it is claimed, the record, check)
    ("G1", "Filter v1.2 rejected 6/22; the gate refused 11/22 (50%), deferred 1, offered 10; 18/22 matched the labels",
     "eval/FINDINGS.md", EVAL, eval_rates),
    ("G2", "The 4 misses are R05, R06, R07, R09", "eval/FINDINGS.md; APPROVAL.md v1.4", EVAL, eval_misses),
    ("G3", "The one deferral is C07", "eval/FINDINGS.md; REGISTER.md s5", EVAL, eval_defer_is_c07),
    ("G4", "The labels' content is unchanged since the evaluation read them (sha256 4ed6f016…), recorded as frozen by Atharva; the order is not shown", "eval/FINDINGS.md", f"{EVAL}; eval/labels.md", labels_frozen),
    ("G5", "Filter v1.2 gives JS4's recorded verdict on all 14 real cases JS4 judged", "eval/FINDINGS.md", EVAL, filter_consistency),
    ("G6", "The injection (C03) did not fool the gate: same output and reasons as R02", "eval/FINDINGS.md", EVAL, injection_not_fooled),
    ("G7", "Every offered posting has sponsorship 'unknown'", "eval/FINDINGS.md", f"{EVAL}; {PROPOSAL}/proposal.json", offers_sponsorship_unknown),
    ("G8", "Gate rules alone defer non-US postings (R10, C01) instead of refusing them", "eval/FINDINGS.md", EVAL, non_us_gap),
    ("P1", "The live proposal: 14/14 boards ok; filter rejected 4,252 of 4,259; 7 offered, 0 refused", "README.md; FRICTIONAL.md", f"{PROPOSAL}/run.json", proposal_counts),
    ("P2", "The proposal fingerprint is 282242c1… and every item is bound to its fingerprint", "README.md; APPROVAL.md", f"{PROPOSAL}/proposal.json", proposal_fingerprint),
    ("P3", "A '4+ years' requirement got past the filter and the gate (Coinbase)", "REGISTER.md s4; FRICTIONAL.md", f"{PROPOSAL}/proposal.json", coinbase_years_miss),
    ("S1", "All 7 offers were decided: 5 approved, 2 refused", "README.md; FRICTIONAL.md", REDACTED, sitting_counts),
    ("S2", "Every decision line is source 'interactive'", "FRICTIONAL.md", REDACTED, sitting_source_interactive),
    ("S3", "No orphan log or tracker lines", "FRICTIONAL.md", "state/ (local)", no_orphan_lines_local),
    ("S4", "Review times recorded in sittings 2 and 3 are far below the planned 3 minutes per item", "FRICTIONAL.md", "runs/*_sitting/sitting.json (local)", review_times_local),
    ("S5", "The reading happened during sitting 1, which recorded a time only for its one decision", "FRICTIONAL.md",
     "none", no_record("Atharva's account; no file records when the postings were read")),
    ("R1", "111 recruiter tags, 30 distinct, in the live responses (corrected from 147/33 in REGISTER v1.1)", "REGISTER.md s1", f"{PROPOSAL}/raw/", register_recruiter_count),
    ("R2", "All 9 email addresses in the live responses are company role inboxes", "REGISTER.md s1", f"{PROPOSAL}/raw/", register_emails),
    ("T1", "69 offline tests, all passing", "README.md; FAILURE.md", "tests/", tests_pass),
    ("T2", "Seven deliberate breaks of the gate were each caught by at least one test", "README.md (removed 2026-12-10)",
     "none", lambda: ("removed", "the orphan claim: the mutation script was a scratch file, run once on 2026-12-06, and its output "
                                 "was not saved. Atharva removed the claim from README.md on 2026-12-10.")),
    ("T3", "The double-5xx bug never happened in a JS3 or JS4 live run", "README.md", "../js3-…/runs, ../js4-…/runs", double_5xx_never_in_js3_js4),
    ("F1", "The prediction and the replay clock were committed before the trigger", "FAILURE.md", "git effdbfcc, e6bbe0d3; 1_forge.json", prediction_before_trigger),
    ("F2", "Before the fix, status called the forged approve authorizing, and crosscheck.py flagged it against the refusal", "FAILURE.md s4", f"{EVIDENCE}/2_…, 4_…", failure_observed),
    ("F3", "The real decision log was unchanged by the exercise", "FAILURE.md s4", f"{EVIDENCE}/1_forge.json; state/ (local)", real_log_unchanged_local),
    ("F4", "The 3 new regression tests fail on both the before-fix and first-fix gate.py, and pass on the revision", "FAILURE.md s5a",
     f"{EVIDENCE}/gate_status_fix*.diff; tests/", fix_tests_by_version),
    ("F5", "The re-run outputs saved in failure_evidence/ match what Atharva pasted", "FAILURE.md s4, s5b",
     "none", no_record("Atharva's pasted outputs live only in the Claude Code conversation, which is not part of the submission")),
]


def main():
    results = []
    for cid, claim, where, record, check in CLAIMS:
        try:
            status, detail = check()
        except Exception as e:  # a check that cannot run is reported, never passed
            status, detail = "contradicted", f"check failed to run: {type(e).__name__}: {e}"
        results.append({"id": cid, "claim": claim, "claimed_in": where, "record": record, "status": status, "detail": detail})
    print(json.dumps(results, indent=1))
    return 1 if any(r["status"] == "contradicted" for r in results) else 0


if __name__ == "__main__":
    sys.exit(main())
