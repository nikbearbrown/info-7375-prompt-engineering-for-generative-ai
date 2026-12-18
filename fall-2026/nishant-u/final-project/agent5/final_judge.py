"""The final agent's verdict on one posting (DELIBERATE-FAILURES.md, the held-out evaluation, the known fits).

The same two stages the shortlist uses, nothing new:
  1. FILTER v2 (agent3.filter.evaluate, version 2) with the shipped résumé skills from
     data/resume.example.json: accept / reject / abstain.
  2. The skip checks of agent5.evaluate.judge (liveness -> authorization -> location -> keyword -> filter):
     skip on the first that applies (all are recorded); otherwise keep if FILTER v2 accepted, else defer.
A posting read from a board list counts as "live" unless told otherwise; per_job_status is a saved per-job
HTTP status if there is one. Nothing here was tuned to the held-out labels.
"""
import json
from pathlib import Path

from agent3 import filter as flt
from agent5 import evaluate

FOLDER = Path(__file__).resolve().parents[1]


def skills():
    return flt.shipped_skills(json.loads((FOLDER / "data" / "resume.example.json").read_text(encoding="utf-8")))


def judge_posting(system, board, job, status="live", per_job_status=None, constructed=False, skill_list=None):
    posting = flt.make_posting(system, board, job)
    f = flt.evaluate(posting, skill_list if skill_list is not None else skills(), version=2)
    candidate = {"key": posting["posting_id"], "title": posting["title"], "location": posting["location"],
                 "text": posting["text"], "status": status, "per_job_status": per_job_status,
                 "filter_verdict": f["verdict"], "filter_rule": f["rule"], "constructed": constructed}
    out = evaluate.judge(candidate)
    out.update(title=posting["title"], location=posting["location"],
               filter={"verdict": f["verdict"], "rule": f["rule"], "reason": f["reason"],
                       "skills_found": f["skills_found"], "practices_found": f["practices_found"]})
    return out
