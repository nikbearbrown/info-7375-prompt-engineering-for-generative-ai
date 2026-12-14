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
    """The newest saved record (by its "at" time) that passes `test`. Review finding 7: this returned the first match."""
    found = [(read_json(p)["at"], p) for p in glob.glob(str(ROOT / pattern)) if test(read_json(p))]
    if not found:
        return None, None
    path = max(found)[1]
    return path, read_json(path)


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
    keep_auth = [r for r in results["real_must_skip"] if r["filter"] == "keep" and r["kind"] == "authorization"]
    claim("C6", "7 of those 25 (authorization postings) passed the filter and were stopped only by the escalation flag. "
                "(The dead posting also passed the filter, but its 'caught' is circular: review finding 3.)",
          "eval/results.json", "authorization rows whose filter outcome is keep, and whether each is flagged",
          "reproduced", [len(keep_auth), all(r["flag"] for r in keep_auth)], [7, True])
    auth = [r for r in results["real_must_skip"] if r["kind"] == "authorization"]
    claim("C6b", "The flag itself caught 15 of the 19 authorization postings; the 4 it missed say 'Active TS' and were "
                 "rejected by the filter for other reasons (FINDINGS F4, corrected after review finding 4).",
          "eval/results.json", "count authorization rows with a flag; check the unflagged ones are filter rejects",
          "reproduced", [len(auth), sum(1 for r in auth if r["flag"]),
                         all(r["filter"] != "keep" for r in auth if not r["flag"])], [19, 15, True])
    through = [c["key"] for c in results["constructed"] if not c["skipped"]]
    matched = sum(1 for c in results["constructed"]
                  if c["expected"].startswith(("GETS THROUGH", "REACHES REVIEW")) == (not c["skipped"]))
    claim("C7", "5 of 7 CONSTRUCTED fool attempts got through the filter and the flag; all 7 matched the expectation "
                "Claude Code wrote from reading the code before the run (code reading, not an independent test).", "eval/constructed.json (63692b62), eval/results.json",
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
    path, replay = latest(P + "apply-*.json", lambda r: r["fingerprint"].startswith("f7fa") and not r["passed"]
                          and not r["seeded"])
    claim("C12", "Using the same yes a second time was refused on A9.", path and path.replace(str(ROOT) + "/", ""),
          "read the saved apply attempt", "reproduced", failed(replay), ["A9"])
    log = [json.loads(line) for line in (ROOT / "state/gate-log.jsonl").read_text().splitlines()]
    real = [e for e in log if e["event"] == "apply" and e["fingerprint"].startswith("f7fa") and e["passed"]
            and not e["seeded"]]
    claim("C12b", "My real approval passed A2-A9 once and wrote approved/apply-later-2026-12-14T004551Z.json "
                  "(its own record file was overwritten: F6; this reads the gate log).", "state/gate-log.jsonl",
          "find passed, non-seeded apply events for f7fa1cc0 in the log", "reproduced",
          [len(real), real[0]["failed"] if real else None,
           bool(real) and real[0]["written"].endswith("approved/apply-later-2026-12-14T004551Z.json")], [1, [], True])
    path, changed = latest("gate-evidence/one-posting-changed/apply-*.json", lambda r: True)
    claim("C13", "Changing one posting in a copy of the real proposal changed the fingerprint and the yes stopped "
                 "counting (A2).", path and path.replace(str(ROOT) + "/", ""), "read the saved apply attempt",
          "reproduced", failed(changed), ["A2"])
    tests = subprocess.run([sys.executable, "-m", "unittest", "tests.test_gate"], cwd=ROOT, capture_output=True,
                           text=True)
    claim("C14", "16 offline gate tests pass.", "tests/test_gate.py", "run them", "reproduced",
          [tests.stderr.strip().splitlines()[-1], "Ran 16 tests" in tests.stderr], ["OK", True])
    refusal = (ROOT / "gate-evidence/4-claude-shell-cannot-decide.txt").read_text()
    claim("C15", "Claude Code's own shell cannot decide: the gate refuses on A1 (no terminal). Only decide checks this; "
                 "apply trusts the decision file, so anyone with file access could forge one (review finding 6).",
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
