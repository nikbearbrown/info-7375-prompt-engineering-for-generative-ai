"""tests/CASES.md: "Each rule's tests must fail when that rule is removed from the code."

Removes one rule at a time (by patching it out in memory; no file is changed), runs that rule's tests, and reports
whether they caught it. Exit 0 only if every mutation is caught.

    python scripts/mutation_check.py
"""
import io
import re
import sys
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from sponsorscout import gates, lca, llm, mask, names, policy, rules, stages, verdict  # noqa: E402
from sponsorscout.budget import Budget  # noqa: E402
from sponsorscout.run import Run  # noqa: E402

NEVER = re.compile(r"(?!x)x")
_decide = verdict.decide


def rule_3_before_2(R, H, evals, fetch_problems, so_check, board_states):
    if [e for e in evals if e["would_qualify_but_excluded"]] and not fetch_problems:
        return "SKIP", 3, "mutant"
    return _decide(R, H, evals, fetch_problems, so_check, board_states)


def no_rule_1(R, H, evals, fetch_problems, so_check, board_states):
    return _decide(R, H, evals, [], None, board_states)


def h_gives_network(R, H, evals, fetch_problems, so_check, board_states):
    return _decide(R or H, H, evals, fetch_problems, so_check, board_states)


def naive_years(text):
    mins = [int(m.group(1)) for m in re.finditer(r"(\d{1,2})\D{0,3}years?", text or "", re.I)]
    ok = not mins or max(mins) <= 2
    return {"ok": ok, "min_years": max(mins) if mins else None, "quote": None, "why": "mutant"}


def substring_endings(name):
    s = re.sub(r"[^A-Z0-9]+", "", (name or "").upper())
    changed = True
    while changed:
        changed = False
        for e in sorted(names.ENDINGS, key=len, reverse=True):
            if s.endswith(e) and len(s) > len(e):
                s, changed = s[:-len(e)], True
    return s


MUTATIONS = [
    ("title: seniority words ignored", [mock.patch.object(rules, "SENIORITY", NEVER)], ["test_rules.Titles.test_TC20"]),
    ("title: 'data' only as a whole word", [mock.patch.object(rules, "DATA_WORD", re.compile(r"\bdata\b", re.I))],
     ["test_rules.Titles.test_TC21"]),
    ("years rule removed", [mock.patch.object(rules, "YEARS", NEVER)], ["test_rules.Years"]),
    ("years: any number before 'year' counts", [mock.patch.object(rules, "years_rule", naive_years)],
     ["test_rules.Years.test_TC24"]),
    ("years: TC-63 wordings not read", [mock.patch.object(rules, "YEARS", re.compile(
        r"(?<![\w.-])" + rules._N + r"(?:\s*(?:-|to)\s*" + rules._N + r")?\s*(\+|\s+or\s+more)?\s+(?:years?|yrs?)\b", re.I)),
        mock.patch.object(rules, "A_YEAR", NEVER), mock.patch.object(rules, "DECADE", NEVER)],
     ["test_rules.YearsTC63.test_TC63_new_wordings"]),
    ("location rule removed", [mock.patch.object(rules, "LOC_SPLIT", re.compile(r"$^"))], ["test_rules.Location.test_TC25"]),
    ("location: substring match", [mock.patch.object(rules, "location_rule", lambda loc, ex: {
        "ok": not any(e.lower() in (loc or "").lower() for e in ex), "location": loc, "hit": None, "why": "m"})],
     ["test_rules.Location.test_TC26"]),
    ("exclusion rule removed", [mock.patch.object(rules, "exclusion_rule",
                                                  lambda t: {"excluded": False, "kind": None, "quote": None})],
     ["test_rules.Exclusion.test_TC28", "test_verdicts.VerdictRules.test_TC06"]),
    ("exclusion: any 'citizenship' word excludes", [mock.patch.object(rules, "CITIZEN_REQ", re.compile("citizenship", re.I))],
     ["test_rules.Exclusion.test_TC29"]),
    ("legal endings not removed", [mock.patch.object(names, "ENDINGS", frozenset())], ["test_lca.Names.test_TC12"]),
    ("endings removed as substrings", [mock.patch.object(names, "norm_name", substring_endings)],
     ["test_lca.Names.test_TC13"]),
    ("R: Denied/Withdrawn counted", [mock.patch.object(lca, "R_STATUSES", frozenset(
        {"Certified", "Certified - Withdrawn", "Denied", "Withdrawn"}))], ["test_lca.RecentFiling.test_TC14"]),
    ("R: any visa class", [mock.patch.object(lca, "recent_filings", lambda rows, newest: [
        r for r in rows if r["CASE_STATUS"] in lca.R_STATUSES])], ["test_lca.RecentFiling.test_TC15"]),
    ("R: no 3-month window", [mock.patch.object(lca, "WINDOW_MONTHS", 1200)],
     ["test_lca.RecentFiling.test_TC16", "test_lca.RecentFiling.test_TC17"]),
    ("verdict rule 1 removed", [mock.patch.object(verdict, "decide", no_rule_1)],
     ["test_verdicts.VerdictRules.test_TC04", "test_verdicts.VerdictRules.test_TC05", "test_llm.SecondOpinion"]),
    ("rule 3 checked before rule 2", [mock.patch.object(verdict, "decide", rule_3_before_2)],
     ["test_verdicts.VerdictRules.test_TC07"]),
    ("H treated like R", [mock.patch.object(verdict, "decide", h_gives_network)], ["test_verdicts.VerdictRules.test_TC09"]),
    ("LLM quote check removed", [mock.patch.object(llm, "quote_found", lambda q, s: True)],
     ["test_llm.SecondOpinion.test_TC31"]),
    ("G1 TTY check removed", [mock.patch.object(gates, "_tty", lambda io: {"stdin": True, "stdout": True})],
     ["test_gates.G1.test_TC39_piped_stdin_is_refused_and_nothing_recorded"]),
    ("G1 typed-SHA check removed", [mock.patch.object(gates, "typed_matches", lambda t, sha: True)],
     ["test_gates.G1.test_TC38_wrong_sha_typed_is_invalid"]),
    ("G0 checks removed", [mock.patch("sponsorscout.persona.g0_problems", lambda p, today: [])],
     ["test_gates.G0.test_TC36_expired_opt_stops_before_any_call", "test_gates.G0.test_TC37_bad_persona_files"]),
    ("host allow-list removed", [mock.patch.object(policy, "check_request", lambda *a: None)], ["test_policy.AllowLists.test_TC45_refused_before_sending"]),
    ("write guard removed", [mock.patch.object(policy, "check_write", lambda p, r: Path(p))],
     ["test_policy.AllowLists.test_TC46_writes_outside_out_are_refused"]),
    ("masking removed", [mock.patch.object(mask, "mask", lambda t: t or "")],
     ["test_policy.PersonalData.test_TC50_raw_kept_byte_for_byte_outputs_masked",
      "test_llm.SecondOpinion.test_TC34_one_call_only_title_passing_postings_masked_no_lca"]),
    ("scan removed", [mock.patch.object(mask, "scan_paths", lambda paths: [])], ["test_policy.PersonalData.test_TC51_planted_email_fails_the_scan"]),
    ("request budget removed", [mock.patch.object(Budget, "charge_request", lambda self: None)], ["test_budget.Budgets.test_TC52_request_limit"]),
    ("canary removed", [mock.patch.object(stages, "canary", lambda http, run, cfg: None)], ["test_budget.Canary"]),
    ("held-out label check removed", [mock.patch.object(stages, "labels_ok", lambda d: (True, ""))], ["test_budget.HeldOutLabels"]),
    ("manifest check removed", [mock.patch.object(Run, "verify", lambda self, prefixes=None: [])],
     ["test_replay.Replay.test_TC58_an_edit_that_changes_no_verdict_is_still_caught"]),
]


def run_tests(ids):
    loader = unittest.TestLoader()
    suite = unittest.TestSuite()
    for i in ids:
        mod, _, rest = i.partition(".")
        cls, _, meth = rest.partition(".")
        m = __import__(f"tests.{mod}", fromlist=["x"])
        if not meth:
            suite.addTests(loader.loadTestsFromTestCase(getattr(m, cls)))
            continue
        c = getattr(m, cls)
        for name in loader.getTestCaseNames(c):
            if name.startswith(meth):
                suite.addTest(c(name))
    r = unittest.TextTestRunner(stream=io.StringIO(), verbosity=0).run(suite)
    return r.testsRun, len(r.failures) + len(r.errors)


def main():
    survived = 0
    base_run, base_bad = run_tests(sorted({t for _, _, ts in MUTATIONS for t in ts}))
    print(f"baseline: {base_run} tests, {base_bad} failing")
    if base_bad:
        print("baseline must be green first")
        return 2
    for label, patches, ids in MUTATIONS:
        for p in patches:
            p.start()
        try:
            n, bad = run_tests(ids)
        finally:
            for p in reversed(patches):
                p.stop()
        caught = bad > 0
        survived += not caught
        print(f"{'caught  ' if caught else 'SURVIVED'}  {label:45s} {bad} failure(s) across {n} test(s)")
    print(f"\n{len(MUTATIONS) - survived}/{len(MUTATIONS)} mutations caught")
    return 0 if survived == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
