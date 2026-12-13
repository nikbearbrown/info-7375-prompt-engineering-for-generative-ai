"""The final report: each sentence is a CLAIM that names the record meant to support it and the value it states.
The report does not check itself; js5/claimcheck.py (separate code) reads the records and decides.
Usage: python3 -m js5.report --run dec13 [--draft]   ->  out/report/report.json, out/report/report.md
  --draft also includes one claim with no record behind it. It was PLANTED by Claude Code, so the checker has an orphan
  to flag; Anisha's final report (without --draft) leaves it out."""
import argparse, json, sys
from pathlib import Path
from js5 import io


def claims(run, draft=False):
    ev = json.loads(Path("out/eval/result.json").read_text())
    gd = json.loads(Path(f"out/{run}/gate_decision.json").read_text())
    gn = json.loads(Path(f"out/{run}/gate_decision_narrowed.json").read_text())
    prop = json.loads(Path(f"out/{run}/proposal_narrowed.json").read_text())
    as_of = min(x["at"] for x in json.loads(Path(f"out/{run}/live_at_approval_narrowed.json").read_text()))   # review finding #4
    c = [
     {"id": "C1", "text": f"On my 20 blind candidates the agent skipped {ev['agent_skip']} of {ev['n']}.", "kind": "eval_count", "field": "agent_skip", "value": ev["agent_skip"]},
     {"id": "C2", "text": f"I marked {ev['my_skip']} of {ev['n']} as must-skip, blind, before seeing the agent's decisions.", "kind": "my_labels_skip", "value": ev["my_skip"]},
     {"id": "C3", "text": f"The agent and I agreed on {ev['agree']} of {ev['n']}.", "kind": "eval_count", "field": "agree", "value": ev["agree"]},
     {"id": "C4", "text": "The agent kept 2 postings I said it must skip (the two 'FP&A Analyst' jobs).", "kind": "eval_fooled", "value": 2},
     {"id": "C5", "text": f"The gate refused the agent's {len(gd['reviewed'])}-posting shortlist.", "kind": "gate_decision", "file": f"out/{run}/gate_decision.json", "value": "REFUSE"},
     {"id": "C6", "text": "The narrowed 1-posting shortlist was approved by Anisha, and the gate said APPROVE.", "kind": "gate_decision", "file": f"out/{run}/gate_decision_narrowed.json", "value": "APPROVE", "approver": "Anisha"},
     {"id": "C7", "text": f"Every shortlisted job was live as of {as_of} ({len(prop['postings'])} of {len(prop['postings'])}, direct GET at my approval; my rule trusts this for 2 hours).", "kind": "all_live",
      "proposal": f"out/{run}/proposal_narrowed.json", "live_records": f"out/{run}/live_at_approval_narrowed.json", "value": True, "as_of": as_of},
     {"id": "C8", "text": "The approval expires 24 hours after it was given.", "kind": "expiry_hours", "file": f"out/{run}/gate_decision_narrowed.json", "value": 24},
     {"id": "C9", "text": "Changing one posting's location after approval cancels the approval; adding only spaces does not.", "kind": "change_cases", "value": {"location": "REFUSE", "spaces": "APPROVE"}},
     {"id": "C10", "text": "All 14 gate tests pass, and the test files are unchanged since frozen.", "kind": "log_contains", "file": "logs/05_after_fix.txt", "value": ["Ran 14 tests", "OK", "tests/test_gate.py: OK", "tests/test_gate_regression.py: OK"]},
     {"id": "C11", "text": "10 of 10 deliberate wrong versions of the gate were caught by the tests.", "kind": "log_contains", "file": "logs/05_after_fix.txt", "value": ["10 of 10 wrong versions caught"]},
     {"id": "C12", "text": "The live run on 2026-12-13 collected 1,717 postings from 5 boards, all 5 ok.", "kind": "collection", "run": run, "value": {"postings": 1717, "boards_ok": 5}},
    ]
    if draft:
        c.append({"id": "C13", "text": "The approved job is a good fit for Nadia's skills.", "kind": None, "value": None})
    return c


def main(argv=None):
    ap = argparse.ArgumentParser(); ap.add_argument("--run", required=True); ap.add_argument("--draft", action="store_true")
    ap.add_argument("--out", default="out/report"); a = ap.parse_args(argv)
    cs = claims(a.run, a.draft); Path(a.out).mkdir(parents=True, exist_ok=True)
    io.write(Path(a.out, "report.json"), json.dumps(cs, indent=1, ensure_ascii=False))
    io.write(Path(a.out, "report.md"), "# Final report (JS5)\n\n" + "\n".join(f"- **{c['id']}** {c['text']}" for c in cs) + "\n")
    print(f"{len(cs)} claims -> {a.out}/report.json"); return 0


if __name__ == "__main__": sys.exit(main())
