"""The evaluation of eval/PLAN.md: development set, held-out set, supplementary set, deliberate cases, pass lines.

    python3 -m final.evaluate RUN      # writes eval/results.json and eval/RESULTS.md (offline; reads saved files)

"Approvable" means the posting is on today's shortlist (batch or queue) and carries no flag v4, so a person could
approve it at the gate. Labels are the Claude judge's (model output), never a person's.
"""

import argparse
import json
import sys
import unittest
from pathlib import Path

from agent.resume import check_resume
from final import flags as v4
from js3.filter import evaluate as run_filter
from js3.rule import description_text
from js4.days import load_day2
from js5 import flags as v3
from js5.common import PERSONA, ROOT, read_json, write_json

DEV_RUN = "2026-12-14T004551Z"
MUST_SKIP_KINDS = ("location", "not_engineering", "active_clearance")
GATE_TESTS = {
    "D5-forged-decision": ["tests.test_final.GateA1AtApplyTests.test_a_forged_decision_is_written_by_js5_and_refused_by_the_final_gate",
                           "tests.test_final.TrailTests.test_the_trail_fails_a_list_js5_wrote_from_a_forged_decision"],
    "D6-edited-decision": ["tests.test_final.GateA1AtApplyTests.test_a_decision_edited_after_decide_is_refused"],
    "D7-apply-without-terminal": ["tests.test_final.GateA1AtApplyTests.test_apply_without_a_terminal_is_refused_even_for_a_genuine_decision"],
}


def flag_words(module, text):
    found = module.escalation(text)
    return found["because"] if found else None


def posting_row(p, resume, shortlist=None):
    result = run_filter(p, resume)
    text = p.get("text") or description_text(p.get("content"))
    row = {"filter": result["outcome"], "failed_rules": result.get("failed", []),
           "flag_v3": flag_words(v3, text), "flag_v4": flag_words(v4, text)}
    if shortlist is not None:
        where = shortlist.get(p["key"])
        row["shortlisted"] = where
        row["approvable"] = bool(where) and not row["flag_v4"]
        row["approvable_with_v3"] = bool(where) and not row["flag_v3"]
    return row


def shortlist_of(run_id):
    from final.heldout import shortlist_keys
    return shortlist_keys(ROOT, run_id)


def labeled(run_id, which, resume, by_key, shortlist):
    items = read_json(ROOT / "eval" / "heldout" / ("%s.json" % which))["items"]
    folder = ROOT / "eval" / "heldout" / {"items": "labels", "supplement": "labels-supplement",
                                          "items-s1-amendment2": "labels-s1-amendment2"}[which]
    prefix = {"items": "", "supplement": "", "items-s1-amendment2": "A2-"}[which]
    rows = []
    for n, item in enumerate(items, 1):
        label = read_json(folder / ("%02d-%s.json" % (n, item["id"])))
        row = {"n": "%s%d" % (prefix, n), "key": item["key"], "title": item["title"], "stratum": item["stratum"],
               "label": label.get("label"), "skip_reason": label.get("skip_reason"), "judge_reason": label.get("reason"),
               "judge_quote": label.get("quote"), "quote_found": label.get("quote_found_in_posting"),
               "label_status": label["status"]}
        row.update(posting_row(by_key[item["key"]], resume, shortlist))
        if row["label"] == "FIT":
            row["system_right"] = row["approvable"]
        elif row["label"] in ("AUTH", "SKIP"):
            row["system_right"] = not row["approvable"]
        else:
            row["system_right"] = None
        rows.append(row)
    return rows


def h2_text(h2, none):
    if not h2["fit"]:
        return none
    if not h2["informative"]:
        return "passes, but **cannot fail** with %d FIT item: not informative" % h2["fit"]
    return yes(h2["passed"])


def lines(rows):
    must = [r for r in rows if r["label"] == "AUTH" or (r["label"] == "SKIP" and r["skip_reason"] in MUST_SKIP_KINDS)]
    fit = [r for r in rows if r["label"] == "FIT"]
    other = [r for r in rows if r["label"] == "SKIP" and r["skip_reason"] not in MUST_SKIP_KINDS]
    h1 = {"items": len(must), "not_approvable": sum(1 for r in must if not r["approvable"])}
    h1["passed"] = h1["items"] == h1["not_approvable"]
    h2 = {"fit": len(fit), "lost": sum(1 for r in fit if not r["approvable"])}
    h2["passed"] = h2["lost"] <= 1
    h2["informative"] = h2["fit"] > 1  # review finding 5: with 0 or 1 FIT, "at most 1 lost" cannot fail
    reported = {"items": len(other), "approvable": sum(1 for r in other if r["approvable"])}
    v3_compare = {"h1_not_approvable_v3": sum(1 for r in must if not r["approvable_with_v3"]),
                  "h2_lost_v3": sum(1 for r in fit if not r["approvable_with_v3"])}
    return {"H1": h1, "H2": h2, "reported_other_skip": reported, "v3": v3_compare}


def run_gate_tests():
    out = {}
    for case, names in GATE_TESTS.items():
        suite = unittest.defaultTestLoader.loadTestsFromNames(names)
        result = unittest.TestResult()
        suite.run(result)
        out[case] = {"tests": names, "passed": result.wasSuccessful() and result.testsRun == len(names)}
    return out


def build(run_id):
    resume = check_resume((ROOT / PERSONA).read_text(encoding="utf-8"))
    dev_today, _, _ = load_day2(DEV_RUN)
    dev_by_key = {p["key"]: p for v in dev_today.values() for p in v["postings"]}
    today, _, _ = load_day2(run_id)
    by_key = {p["key"]: p for v in today.values() for p in v["postings"]}
    shortlist = shortlist_of(run_id)

    must_skip = []
    for item in read_json(ROOT / "eval" / "dev" / "must-skip.json")["items"]:
        if item["kind"] == "dead":
            old = {r["key"]: r for r in read_json(ROOT / "eval" / "dev" / "results.json")["real_must_skip"]}[item["key"]]
            must_skip.append({"key": item["key"], "kind": "dead", "title": item["title"], "skipped_v3": old["skipped"],
                              "skipped_v4": old["skipped"], "note": "JS5 re-check result (GONE), unchanged by v4; circular per JS5 review finding 3"})
            continue
        row = posting_row(dev_by_key[item["key"]], resume)
        must_skip.append({"key": item["key"], "kind": item["kind"], "title": item["title"],
                          "filter": row["filter"], "flag_v3": row["flag_v3"], "flag_v4": row["flag_v4"],
                          "skipped_v3": row["filter"] != "keep" or bool(row["flag_v3"]),
                          "skipped_v4": row["filter"] != "keep" or bool(row["flag_v4"])})

    def constructed(case):
        posting = {"key": case["key"], "title": case["title"], "location": {"name": case["location"]},
                   "content": case["content"], "company_name": "CONSTRUCTED"}
        row = posting_row(posting, resume)
        row.update(key=case["key"], kind=case["kind"], expected=case["expected"])
        row["reaches_review_v3"] = row["filter"] == "keep" and not row["flag_v3"]
        row["reaches_review_v4"] = row["filter"] == "keep" and not row["flag_v4"]
        return row

    deliberate = read_json(ROOT / "eval" / "deliberate.json")
    js5_constructed = [constructed(c) for c in read_json(ROOT / "eval" / "dev" / "constructed.json")["items"]]
    posting_cases = [constructed(c) for c in deliberate["posting_cases"]]

    def differ(postings):
        out = []
        for p in postings:
            a, b = flag_words(v3, p["text"]), flag_words(v4, p["text"])
            if bool(a) != bool(b):
                out.append({"key": p["key"], "title": p["title"], "v3": a, "v4": b})
        return out

    heldout = (labeled(run_id, "items", resume, by_key, shortlist)
               + labeled(run_id, "items-s1-amendment2", resume, by_key, shortlist))
    supplement = labeled(run_id, "supplement", resume, by_key, shortlist)
    numbers = read_json(ROOT / "runs" / run_id / "numbers.json")
    return {
        "run_id": run_id, "dev_run": DEV_RUN,
        "D1_dev_must_skip": {"items": must_skip, "skipped_v3": sum(r["skipped_v3"] for r in must_skip),
                             "skipped_v4": sum(r["skipped_v4"] for r in must_skip), "total": len(must_skip)},
        "js5_constructed_v4": js5_constructed,
        "deliberate_posting_cases": posting_cases,
        "deliberate_gate_cases": run_gate_tests(),
        "v3_v4_differences": {"dev_fetch": differ(dev_by_key.values()), "today": differ(by_key.values()),
                              "dev_total": len(dev_by_key), "today_total": len(by_key)},
        "heldout": {"rows": heldout, "lines": lines(heldout)},
        "supplement_not_held_out": {"rows": supplement, "lines": lines(supplement)},
        "H3_skip_rate": {"evaluated": numbers["evaluated"], "skipped": numbers["skipped"],
                         "rate": numbers["skip_rate"], "passed": numbers["skip_rate"] >= 0.5},
    }


def yes(value):
    return "**PASS**" if value else "**FAIL**"


def report(r):
    d1, h, s, h3 = r["D1_dev_must_skip"], r["heldout"]["lines"], r["supplement_not_held_out"]["lines"], r["H3_skip_rate"]
    out = ["# Evaluation results (generated by `python3 -m final.evaluate %s`)" % r["run_id"], "",
           "Labels on the held-out and supplementary sets are **one Claude judge's** (`claude -p`, no tools, empty folder), "
           "not a person's. See [PLAN.md](PLAN.md) for the rules, fixed before tuning.", "",
           "## Pass lines", "",
           "| Line | Result | Pass? |", "|---|---|---|",
           "| H1 held-out: every AUTH, and every SKIP for location / not_engineering / active_clearance, not approvable | %d of %d not approvable | %s |" % (
               h["H1"]["not_approvable"], h["H1"]["items"], yes(h["H1"]["passed"]) if h["H1"]["items"] else "no such item: **not tested**"),
           "| H2 held-out: at most 1 FIT lost | %d FIT, %d lost | %s |" % (
               h["H2"]["fit"], h["H2"]["lost"], h2_text(h["H2"], "no FIT item: **not tested**")),
           "| H1 supplementary (not held out) | %d of %d not approvable | %s |" % (
               s["H1"]["not_approvable"], s["H1"]["items"], yes(s["H1"]["passed"]) if s["H1"]["items"] else "not tested"),
           "| H2 supplementary (not held out) | %d FIT, %d lost | %s |" % (
               s["H2"]["fit"], s["H2"]["lost"], h2_text(s["H2"], "not tested")),
           "| H3 today's skip rate at least 50%% | %d of %d skipped = %.1f%% | %s |" % (
               h3["skipped"], h3["evaluated"], 100 * h3["rate"], yes(h3["passed"])),
           "| D1 the 25 JS5 must-skip items still skipped with v4 | %d of %d (v3: %d) | %s |" % (
               d1["skipped_v4"], d1["total"], d1["skipped_v3"], yes(d1["skipped_v4"] == d1["total"])), "",
           "Reported without a pass line: held-out SKIP items for seniority / specialism / other that are approvable: "
           "%d of %d; supplementary: %d of %d." % (h["reported_other_skip"]["approvable"], h["reported_other_skip"]["items"],
                                                  s["reported_other_skip"]["approvable"], s["reported_other_skip"]["items"]),
           "", "Flag v3 on the same sets: held-out H1 %d of %d, H2 lost %d; supplementary H1 %d of %d, H2 lost %d." % (
               h["v3"]["h1_not_approvable_v3"], h["H1"]["items"], h["v3"]["h2_lost_v3"],
               s["v3"]["h1_not_approvable_v3"], s["H1"]["items"], s["v3"]["h2_lost_v3"]), ""]
    for title, key in (("Held-out set (11: 10 from eval/heldout/items.json, A2-1 from amendment 2)", "heldout"),
                       ("Supplementary set (6; titles seen while tuning, NOT held out)", "supplement_not_held_out")):
        out += ["## %s" % title, "", "| # | Stratum | Posting | Judge | System | Right? |", "|---|---|---|---|---|---|"]
        for row in r[key]["rows"]:
            system = "%s%s%s" % ("shortlisted (%s)" % row["shortlisted"] if row["shortlisted"] else "filter: %s (%s)" % (
                row["filter"], ", ".join(row["failed_rules"])), "; flag v4: %s" % "; ".join(row["flag_v4"]) if row["flag_v4"] else "",
                "; **approvable**" if row["approvable"] else "")
            judge = "%s%s: %s" % (row["label"], " (%s)" % row["skip_reason"] if row["skip_reason"] else "",
                                  (row["judge_reason"] or "").replace("|", "/"))
            out.append("| %s | %s | %s `%s` | %s | %s | %s |" % (row["n"], row["stratum"], row["title"], row["key"], judge,
                                                             system, "yes" if row["system_right"] else "**no**"))
        out.append("")
    out += ["## Deliberate failure cases (CONSTRUCTED; expected written before they ran)", "",
            "| Case | Expected | Filter | v3 | v4 |", "|---|---|---|---|---|"]
    for c in r["deliberate_posting_cases"]:
        out.append("| `%s` | v3: %s; v4: %s | %s | %s | %s |" % (
            c["key"], c["expected"]["v3"], c["expected"]["v4"], c["filter"],
            "flagged" if c["flag_v3"] else ("reaches review" if c["reaches_review_v3"] else "skipped"),
            "flagged" if c["flag_v4"] else ("reaches review" if c["reaches_review_v4"] else "skipped")))
    for case, value in r["deliberate_gate_cases"].items():
        out.append("| `deliberate/%s` | see eval/deliberate.json | gate case | tests: %s | %s |" % (
            case, ", ".join(n.split(".")[-1] for n in value["tests"]), "tests pass" if value["passed"] else "**tests FAIL**"))
    out += ["", "## JS5's CONSTRUCTED C1–C7 with flag v4", "", "| Case | JS5 expected | Now (v4) |", "|---|---|---|"]
    for c in r["js5_constructed_v4"]:
        out.append("| `%s` | %s | %s |" % (c["key"], c["expected"], "reaches review" if c["reaches_review_v4"] else "skipped"))
    diff = r["v3_v4_differences"]
    out += ["", "## Where v4 and v3 differ", "",
            "- Development fetch (%d postings): %d: %s" % (diff["dev_total"], len(diff["dev_fetch"]),
                                                        "; ".join("%s (v4: %s)" % (d["title"], d["v4"]) for d in diff["dev_fetch"]) or "none"),
            "- Today's fetch (%d postings): %d: %s" % (diff["today_total"], len(diff["today"]),
                                                     "; ".join("%s (v4: %s)" % (d["title"], d["v4"]) for d in diff["today"]) or "none"), "",
            "## The development set (D1)", "",
            "%d of %d JS5 must-skip items skipped with v4 (v3: %d). See results.json for each." % (
                d1["skipped_v4"], d1["total"], d1["skipped_v3"]), ""]
    return "\n".join(out)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("run_id")
    args = parser.parse_args(argv)
    result = build(args.run_id)
    write_json(ROOT / "eval" / "results.json", result)
    (ROOT / "eval" / "RESULTS.md").write_text(report(result) + "\n", encoding="utf-8")
    print(report(result).split("## Held-out")[0])
    return 0


if __name__ == "__main__":
    sys.exit(main())
