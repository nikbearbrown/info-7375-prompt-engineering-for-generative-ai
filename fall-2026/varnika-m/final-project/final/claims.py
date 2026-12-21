"""The claim-to-evidence graph (CLAIMS.md): every number the packet states, recomputed from the saved records.

    python3 -m final.claims        # recomputes each claim, writes claims-check.json, exits 1 if any claim fails

Each claim names the record it is recomputed from. A claim is "pass" only when the recomputed value equals the
value the packet states. It checks numbers and states, not judgments: whether a posting is a good job is not here.
"""

import glob
import hashlib
import json
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RUN = "2026-12-20T200432Z"
STATED = {  # the values the README and the packet state
    "tests": 166,
    "fetch_boards": {"greenhouse/anthropic": 725, "lever/palantir": 315, "ashby/linear": 32},
    "fetch_requests": 4,
    "missing_board": "not_found",
    "check_run": "SUPPORTED",
    "fingerprint_prefix": "b34b48a4f40fe933",
    "batch": 10, "queue": 35, "flagged_in_batch": 7, "evaluated": 1072, "skipped": 1015,
    "heldout_items": 11, "heldout_right": 11, "heldout_fit": 1,
    "supplement_items": 6, "supplement_right": 5,
    "dev_must_skip_v4": 25,
    "deliberate_posting_as_expected": 7, "deliberate_gate_tests_pass": 3,
    "v3_v4_differ_dev": 2, "v3_v4_differ_today": 2,
    "controlled_failure": {"1_js5_wrote": True, "2_trail_failed": ["T3", "T6"], "3a_failed": ["A1b", "A1a"],
                           "3a_written": None, "3b_failed": ["A1a"], "3b_written": None, "4_written": True,
                           "4_trail_passed": True},
    "judge_calls": 17, "judge_cost_usd": 0.80,
    "real_lists_written": 0,
    "links_outside": 3,
}


def links_now():
    """The same reading as js5.links, split by whether a link stays inside this folder."""
    from js5.links import LINK
    import re
    inside_broken, outside, outside_missing = [], [], []
    for md in sorted(ROOT.rglob("*.md")):
        if "seeded" in md.parts:
            continue
        for target in LINK.findall(md.read_text(encoding="utf-8")):
            if re.match(r"[a-z]+:", target) or target.startswith("#"):
                continue
            path = (md.parent / target.split("#")[0]).resolve()
            name = "%s -> %s" % (md.relative_to(ROOT), target)
            if path == ROOT or ROOT in path.parents:
                if not path.exists():
                    inside_broken.append(name)
            else:
                outside.append(name)
                if not path.exists():
                    outside_missing.append(name)
    return inside_broken, outside, outside_missing


def read(rel):
    return json.loads((ROOT / rel).read_text(encoding="utf-8"))


def claims():
    out = []

    def claim(cid, text, source, stated, found):
        out.append({"id": cid, "claim": text, "recomputed_from": source, "stated": stated, "found": found,
                    "pass": stated == found})

    suite = unittest.defaultTestLoader.discover(str(ROOT / "tests"), top_level_dir=str(ROOT))
    result = unittest.TestResult()
    suite.run(result)
    claim("C1", "the offline test suite passes", "tests/ (run now)", {"tests": STATED["tests"], "ok": True},
          {"tests": result.testsRun, "ok": result.wasSuccessful()})

    record = read("jobs/runs/%s.json" % RUN)
    counts = {b["key"]: b.get("counts", {}).get("postings") for b in record["boards"] if b.get("status") == "ok"}
    missing = [b.get("reason") for b in record["boards"] if b["key"].endswith("deliberately-missing-board")]
    claim("C2", "today's live fetch read 725 + 315 + 32 postings with 4 GET requests; the deliberately missing board was not found",
          "jobs/runs/%s.json" % RUN, {"boards": STATED["fetch_boards"], "requests": STATED["fetch_requests"],
                                      "missing": STATED["missing_board"]},
          {"boards": counts, "requests": record["budget"]["used"]["requests"], "missing": missing[0] if missing else None})

    verdict = subprocess.run([sys.executable, str(ROOT / "check_run.py"), str(ROOT / ("jobs/runs/%s.json" % RUN))],
                             capture_output=True, text=True, cwd=ROOT).stdout
    claim("C3", "JS2's independent check supports today's run record", "check_run.py (run now)", STATED["check_run"],
          "SUPPORTED" if "the run's claim is SUPPORTED" in verdict else verdict.strip().splitlines()[-1:])

    from final.propose import fingerprint
    proposal, numbers = read("runs/%s/proposal.json" % RUN), read("runs/%s/numbers.json" % RUN)
    claim("C4", "proposal b34b48a4…: 10 in the batch (7 flagged), 35 queued; 1,015 of 1,072 skipped (94.7%)",
          "runs/%s/proposal.json, numbers.json; fingerprint recomputed" % RUN,
          {"fp": STATED["fingerprint_prefix"], "batch": 10, "queue": 35, "flagged": 7, "evaluated": 1072, "skipped": 1015},
          {"fp": fingerprint(proposal)[:16] if fingerprint(proposal) == proposal["fingerprint"] else "MISMATCH",
           "batch": numbers["in_batch"], "queue": numbers["in_queue"], "flagged": numbers["flagged_in_batch"],
           "evaluated": numbers["evaluated"], "skipped": numbers["skipped"]})

    from final import evaluate
    built = evaluate.build(RUN)
    h, s = built["heldout"]["rows"], built["supplement_not_held_out"]["rows"]
    claim("C5", "held-out set: 11 items, the system agrees with the Claude judge on all 11 (10 SKIP, 1 FIT)",
          "eval/heldout/ (labels) + final.evaluate (run now)",
          {"items": STATED["heldout_items"], "right": STATED["heldout_right"], "fit": STATED["heldout_fit"]},
          {"items": len(h), "right": sum(1 for r in h if r["system_right"]), "fit": sum(1 for r in h if r["label"] == "FIT")})
    new_today = {"%s/%s" % (b["key"], p.get("job_id") or p.get("id")) for b in read("jobs/runs/%s.json" % RUN)["boards"]
                 for p in (b.get("new_postings") or [])}
    unseen = sorted(r["key"] for r in h if r["key"] in new_today)
    claim("C16", "only 2 of the 11 held-out postings were new in today's fetch; 9 were already in an earlier fetch "
          "(review finding 1)", "jobs/runs/%s.json (new postings per board)" % RUN,
          {"items": 11, "new_today": 2, "fit_is_new": True},
          {"items": len(h), "new_today": len(unseen),
           "fit_is_new": all(r["key"] in new_today for r in h if r["label"] == "FIT")})
    claim("C6", "supplementary set (not held out): 6 items, 5 agree; the miss is DevOps Engineer, over-flagged",
          "eval/heldout/labels-supplement + final.evaluate",
          {"items": STATED["supplement_items"], "right": STATED["supplement_right"], "miss": ["DevOps Engineer"]},
          {"items": len(s), "right": sum(1 for r in s if r["system_right"]),
           "miss": [r["title"] for r in s if not r["system_right"]]})
    d1 = built["D1_dev_must_skip"]
    claim("C7", "all 25 JS5 must-skip items are still skipped with flag v4", "eval/dev/must-skip.json + final.evaluate",
          STATED["dev_must_skip_v4"], d1["skipped_v4"] if d1["total"] == 25 else "total %d" % d1["total"])

    def as_expected(case):
        want = lambda text: "flagged" if text.startswith("FLAGGED") else "reaches review"
        got = lambda flag, reaches: "flagged" if flag else ("reaches review" if reaches else "skipped")
        return (want(case["expected"]["v3"]) == got(case["flag_v3"], case["reaches_review_v3"])
                and want(case["expected"]["v4"]) == got(case["flag_v4"], case["reaches_review_v4"]))
    posting = built["deliberate_posting_cases"]
    claim("C8", "7 deliberate posting cases and 3 deliberate gate cases behave as written before they ran",
          "eval/deliberate.json + final.evaluate + tests",
          {"posting": STATED["deliberate_posting_as_expected"], "gate": STATED["deliberate_gate_tests_pass"]},
          {"posting": sum(1 for c in posting if as_expected(c)),
           "gate": sum(1 for v in built["deliberate_gate_cases"].values() if v["passed"])})
    diff = built["v3_v4_differences"]
    claim("C9", "flag v4 and v3 differ on 2 of 1,057 development postings and 2 of 1,072 today",
          "jobs/raw (both fetches) + final.evaluate",
          {"dev": STATED["v3_v4_differ_dev"], "today": STATED["v3_v4_differ_today"]},
          {"dev": len(diff["dev_fetch"]), "today": len(diff["today"])})

    claim("C10", "the controlled failure's outcome is the one controlled-failure/README.md states (this checks the script "
          "against the README, not against PREDICTION.md)", "controlled-failure/evidence/outcome.json",
          STATED["controlled_failure"], read("controlled-failure/evidence/outcome.json"))

    labels = [json.loads(Path(f).read_text()) for f in glob.glob(str(ROOT / "eval/heldout/labels*/*.json"))]
    claim("C11", "17 judge calls, all accepted, USD 0.80 in total", "eval/heldout/labels*/",
          {"calls": STATED["judge_calls"], "accepted": STATED["judge_calls"], "usd": STATED["judge_cost_usd"]},
          {"calls": len(labels), "accepted": sum(1 for l in labels if l["status"] == "accepted"),
           "usd": round(sum(l.get("total_cost_usd") or 0 for l in labels), 2)})

    lists = sorted((ROOT / "approved").glob("*.json")) if (ROOT / "approved").exists() else []
    claim("C12", "no real apply-later list has been written in this folder", "approved/ (listed now)",
          STATED["real_lists_written"], len(lists))

    copied = read("COPIED.json")["files"]
    bad = [f["path"] for f in copied if hashlib.sha256((ROOT / f["path"]).read_bytes()).hexdigest() != f["sha256"]]
    state = sorted([f["path"] for f in copied if f["path"].startswith("jobs/state/")] + ["agent/tools.py"])
    claim("C13", "every file copied from JS2–JS5 is unchanged since the copy, except jobs/state/ (the agent's memory, "
          "which today's fetch updated by design) and agent/tools.py (the Python 3.12 fix, FINDINGS F9)",
          "COPIED.json (hashes recomputed now)",
          {"files": len(copied), "changed": state}, {"files": len(copied), "changed": bad})

    shortlist = proposal["items"] + read("runs/%s/queue.json" % RUN)["items"]
    claim("C15", "today's shortlist (batch and queue) is 45 postings, all from lever/palantir; 31 carry an escalation flag",
          "runs/%s/proposal.json and queue.json" % RUN,
          {"shortlist": 45, "boards": ["lever/palantir"], "escalated": 31},
          {"shortlist": len(shortlist), "boards": sorted({i["board"] for i in shortlist}),
           "escalated": sum(1 for i in shortlist if i.get("escalate"))})

    inside_broken, outside, outside_missing = links_now()
    claim("C14", "every relative link inside this folder points to a file that exists; %d links leave the folder "
          "(to ../final-project-film/, on GitHub only)" % STATED["links_outside"], "the links in every .md (read now)",
          {"inside_broken": 0, "outside": STATED["links_outside"]},
          dict({"inside_broken": len(inside_broken), "outside": len(outside)},
               **({"first": inside_broken[:3]} if inside_broken else {})))
    out[-1]["note"] = ("outside links that resolve here: %d of %d (0 is expected inside the Canvas zip)"
                       % (len(outside) - len(outside_missing), len(outside)))
    return out


def main():
    rows = claims()
    (ROOT / "claims-check.json").write_text(json.dumps(rows, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    for r in rows:
        print("%s %-4s %s" % ("PASS" if r["pass"] else "FAIL", r["id"], r["claim"]))
        if not r["pass"]:
            print("      stated %s\n      found  %s" % (json.dumps(r["stated"]), json.dumps(r["found"])))
        if r.get("note"):
            print("      note   %s" % r["note"])
    print("%d of %d claims recomputed and equal to what the packet states" % (sum(r["pass"] for r in rows), len(rows)))
    return 0 if all(r["pass"] for r in rows) else 1


if __name__ == "__main__":
    sys.exit(main())
