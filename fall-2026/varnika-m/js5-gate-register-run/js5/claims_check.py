"""The claim-to-evidence graph (CLAIMS.md): each claim in my final report, recomputed from the record that supports it.

    python3 -m js5.claims_check          # prints each claim and writes claims-check.json; exit 1 if any claim fails

Each claim names its record and HOW it is recomputed. "independent" means the recomputation does not reuse the code that
made the number; "reproduced" means it reruns the same code (it can catch a stale or edited file, not a wrong rule).
"""

import glob
import json
import subprocess
import sys

from js5 import recheck
from js5.common import ROOT, read_json, write_json
from js5.propose import fingerprint

RUN1, RUN3 = "2026-12-14T004551Z", "2026-12-14T012158Z"
P = "runs/%s/" % RUN1


def latest(pattern, test):
    for path in sorted(glob.glob(str(ROOT / pattern))):
        result = read_json(path)
        if test(result):
            return path, result
    return None, None


def failed(result):
    return [c["condition"] for c in result["checks"] if not c["passed"]]


def claims():
    out = []

    def claim(cid, text, record, how, kind, value, expected):
        out.append({"id": cid, "claim": text, "record": record, "how": how, "kind": kind,
                    "recomputed": value, "expected": expected, "supported": value == expected})

    boards, facts = recheck.board_jobs(ROOT / ("jobs/runs/%s.json" % RUN1), ROOT)
    claim("C1", "The live run of 2026-12-13 (run %s) evaluated 1,057 postings from 3 boards." % RUN1,
          "jobs/runs/%s.json + jobs/raw/" % RUN1, "count the jobs in each raw body with recheck.py's own parser",
          "independent", sum(len(v) for v in boards.values()), 1057)
    numbers = read_json(ROOT / P / "numbers.json")
    from agent.resume import check_resume
    from js4.claims import make_shortlist
    from js4.days import load_day2
    usable, _, _ = load_day2(RUN1, root=ROOT)
    shortlist, _, kept = make_shortlist(usable, check_resume((ROOT / "persona/aarav-patel.resume.example.json").read_text()))
    claim("C2", "The filter kept 56 and skipped 1,001: a skip rate of 94.7% (at least half: met).",
          P + "numbers.json", "rerun JS3's filter on the raw bodies and compare with numbers.json", "reproduced",
          [kept, 1057 - kept, round((1057 - kept) / 1057, 3), numbers["kept_by_filter"]], [56, 1001, 0.947, 56])
    proposal, queue = read_json(ROOT / P / "proposal.json"), read_json(ROOT / P / "queue.json")
    claim("C3", "44 shortlisted after grouping: 10 in my review, 34 waiting in the queue, not approved.",
          P + "proposal.json, queue.json", "count items in both files and the rerun shortlist", "reproduced",
          [len(shortlist), len(proposal["items"]), len(queue["items"]), queue["status"]],
          [44, 10, 34, "waiting, not approved"])
    claim("C4", "7 of the 10 in my review carry an escalation flag (clearance or U.S. Person).", P + "proposal.json",
          "count items with escalate set", "reproduced", sum(1 for i in proposal["items"] if i["escalate"]), 7)
    results = read_json(ROOT / "eval/results.json")
    claim("C5", "All 25 real must-skip items were skipped (pass line met).", "eval/results.json",
          "count real_must_skip rows with skipped true", "reproduced",
          [len(results["real_must_skip"]), sum(r["skipped"] for r in results["real_must_skip"])], [25, 25])
    only_gate = [r["key"] for r in results["real_must_skip"] if r["filter"] == "keep"]
    claim("C6", "8 of those 25 passed the filter and were stopped only by the re-check (1) or the flag (7).",
          "eval/results.json", "rows whose filter outcome is keep", "reproduced",
          [len(only_gate), sum(1 for r in results["real_must_skip"] if r["filter"] == "keep" and r["kind"] == "dead")],
          [8, 1])
    through = [c["key"] for c in results["constructed"] if not c["skipped"]]
    matched = sum(1 for c in results["constructed"]
                  if c["expected"].startswith(("GETS THROUGH", "REACHES REVIEW")) == (not c["skipped"]))
    claim("C7", "5 of 7 CONSTRUCTED fool attempts got through the filter and the flag, and all 7 matched the expectation "
                "written before the run.", "eval/constructed.json (63692b62), eval/results.json",
          "compare expected with observed for each item", "reproduced", [len(through), matched], [5, 7])
    decision = read_json(ROOT / P / "decision-f7fa1cc0f5c7.json")
    claim("C8", "I decided at my terminal: 3 approve, 7 escalate, bound to fingerprint f7fa1cc0.",
          P + "decision-f7fa1cc0f5c7.json", "read the decision; recompute the proposal's fingerprint", "independent",
          [decision["decided_by"], decision["terminal"], decision["counts"]["approve"], decision["counts"]["escalate"],
           decision["fingerprint"][:8], fingerprint(proposal) == decision["fingerprint"]],
          ["Varnika M", True, 3, 7, "f7fa1cc0", True])
    approved = read_json(ROOT / ("approved/apply-later-%s.json" % RUN1))
    rc = recheck.recheck(proposal, ROOT / ("jobs/runs/%s.json" % RUN3), ROOT,
                         only={p["id"] for p in approved["postings"]})
    claim("C9", "Each of the 3 approved postings was in the board's list at fetch 3 (20:21:58 Eastern), unchanged.",
          "approved/apply-later-%s.json, jobs/runs/%s.json" % (RUN1, RUN3),
          "re-run recheck.py against fetch 3 for the approved ids", "independent",
          [len(approved["postings"]), rc["passed"]], [3, True])
    path, seeded = latest(P + "apply-*-SEEDED.json", lambda r: True)
    claim("C10", "Controlled failure (SEEDED): my old approval, re-checked against a fetch missing posting 3, was "
                 "refused on A7 alone and nothing was written.", path and path.replace(str(ROOT) + "/", ""),
          "read the saved apply attempt", "reproduced", [failed(seeded), seeded["written"]], [["A7"], None])
    recovery = read_json(ROOT / "controlled-failure/recovery/apply-later-SEEDED.json")
    claim("C11", "Recovery: my new decision is bound to dcf10c20 and wrote a SEEDED list of 2 postings.",
          "controlled-failure/recovery/", "read the SEEDED list", "reproduced",
          [recovery["proposal_fingerprint"][:8], len(recovery["postings"])], ["dcf10c20", 2])
    path, replay = latest(P + "apply-*Z.json", lambda r: r["fingerprint"].startswith("f7fa") and not r["passed"]
                          and not r["seeded"])
    claim("C12", "Using the same yes a second time was refused on A9.", path and path.replace(str(ROOT) + "/", ""),
          "read the saved apply attempt", "reproduced", failed(replay), ["A9"])
    path, changed = latest("gate-evidence/one-posting-changed/apply-*.json", lambda r: True)
    claim("C13", "Changing one posting in a copy of the real proposal changed the fingerprint and the yes stopped "
                 "counting (A2).", path and path.replace(str(ROOT) + "/", ""), "read the saved apply attempt",
          "reproduced", failed(changed), ["A2"])
    tests = subprocess.run([sys.executable, "-m", "unittest", "tests.test_gate"], cwd=ROOT, capture_output=True,
                           text=True)
    claim("C14", "14 offline gate tests pass.", "tests/test_gate.py", "run them", "reproduced",
          [tests.stderr.strip().splitlines()[-1], "Ran 14 tests" in tests.stderr], ["OK", True])
    refusal = (ROOT / "gate-evidence/4-claude-shell-cannot-decide.txt").read_text()
    claim("C15", "Claude Code's own shell cannot decide: the gate refuses on A1 (no terminal).",
          "gate-evidence/4-claude-shell-cannot-decide.txt", "read the saved refusal", "reproduced",
          ["refused: A1: decide needs a real terminal" in refusal, "False" in refusal.splitlines()[2]], [True, True])
    return out


def main():
    out = claims()
    write_json(ROOT / "claims-check.json", out)
    for c in out:
        print("%-4s %-11s %s  %s" % (c["id"], "supported" if c["supported"] else "UNSUPPORTED", c["kind"], c["claim"]))
        if not c["supported"]:
            print("     recomputed %r, expected %r" % (c["recomputed"], c["expected"]))
    return 0 if all(c["supported"] for c in out) else 1


if __name__ == "__main__":
    sys.exit(main())
