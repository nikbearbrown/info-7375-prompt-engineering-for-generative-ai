"""P3b: run the locked evaluation set (evalset/cases.json) through the real filter and the real triage.

For each case it records the expected result, the agent's result, which component decided, and pass or fail.
"skip" is matched by a filter reject or a triage refuse. The agent never sees "my review": a case whose expected
component is my review shows what the agent alone would let through.
"""
import json
from pathlib import Path

from agent import ats, filter as filt, rule
from agent4 import common, source

from . import triage

CASES = common.ROOT / "evalset" / "cases.json"


def posting_of(case, root):
    """(job in the filter's shape, the board's raw record, system). A planted posting goes through the same parser."""
    system, board, job_id = case["key"].split(":", 2)
    if case["label"] == "PLANTED":
        body = json.dumps([case["posting"]] if system == "lever" else {"jobs": [case["posting"]]})
    else:
        body = (Path(root) / case["raw"]).read_text(encoding="utf-8")
    jobs = {str(j["id"]): j for j in ats.parse(system, body)}
    return jobs[job_id], source.raw_items(system, body).get(job_id), system


def run_case(case, f, resume, root):
    job, raw, system = posting_of(case, root)
    board = ":".join(case["key"].split(":")[:2])
    d = filt.decide(job, board, resume, f)
    if d.verdict != "keep":
        return {"agent": "skip", "decided_by": "filter", "detail": d.reason}
    item = {"location": d.location, "checks": {"listed": case.get("c1") or {"result": "supported", "reason": "in the list"}}}
    outcome, rule_name, evidence = triage.triage(item, rule.description_text(job), system, raw)
    if outcome == triage.REFUSE:
        return {"agent": "skip", "decided_by": f"triage ({rule_name})", "detail": evidence}
    if outcome in (triage.ESCALATE, triage.DEFER):
        return {"agent": outcome, "decided_by": f"triage ({rule_name})", "detail": evidence[:200]}
    return {"agent": "keep", "decided_by": "filter and triage", "detail": d.reason}


def run(cases_path=CASES, root=common.ROOT):
    doc = json.loads(Path(cases_path).read_text(encoding="utf-8"))
    f = filt.load_filter(Path(root) / doc["filter"])
    resume = json.loads(common.PERSONA.read_text(encoding="utf-8"))
    rows = []
    for c in doc["cases"]:
        got = run_case(c, f, resume, root)
        rows.append({**{k: c[k] for k in ("id", "label", "key", "expected", "component", "why", "claude_code_predicts")},
                     **got, "pass": got["agent"] == c["expected"]})
    return rows


def summary(rows):
    def count(sel):
        sub = [r for r in rows if sel(r)]
        return f"{sum(r['pass'] for r in sub)} of {len(sub)}"
    agent_skipped = [r for r in rows if r["agent"] != "keep"]
    return {
        "all": count(lambda r: True),
        "real": count(lambda r: r["label"] == "REAL"),
        "planted": count(lambda r: r["label"] == "PLANTED"),
        "agent did not keep": f"{len(agent_skipped)} of {len(rows)} (real {sum(r['label'] == 'REAL' for r in agent_skipped)} of {sum(r['label'] == 'REAL' for r in rows)})",
        "fails": [f"{r['id']}: expected {r['expected']}, agent {r['agent']}" for r in rows if not r["pass"]],
        "fooled (expected skip, agent kept)": [r["id"] for r in rows if r["expected"] == "skip" and r["agent"] == "keep"],
        "false rejects (expected keep, agent did not keep)": [r["id"] for r in rows if r["expected"] == "keep" and r["agent"] != "keep"],
        "prediction matched": [r["id"] for r in rows if r["claude_code_predicts"].split(" ")[0] == r["agent"]],
        "prediction missed": [r["id"] for r in rows if r["claude_code_predicts"].split(" ")[0] != r["agent"]],
    }


def markdown(rows, s, ran_at, cases_sha):
    L = ["# Evaluation set results (P3b)", "",
         f"Ran {ran_at} with `python3 -m agent5 eval`. Cases and expected results: evalset/cases.json, sha256 {cases_sha}, "
         "committed before this run.", "",
         "| Case | Label | Posting | Expected | By | Agent | Decided by | Pass | Claude Code predicted |", "|---|---|---|---|---|---|---|---|---|"]
    for r in rows:
        L.append(f"| {r['id']} | {r['label']} | {r['key']} | {r['expected']} | {r['component']} | {r['agent']} | {r['decided_by']} | "
                 f"{'yes' if r['pass'] else 'NO'} | {r['claude_code_predicts']} |")
    L += ["", "Summary:", ""] + [f"- {k}: {v}" for k, v in s.items()] + ["", "Reasons, per case:", ""]
    L += [f"- {r['id']}: {r['detail']}" for r in rows]
    return "\n".join(L) + "\n"
