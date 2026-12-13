"""One real Claude call: draft a status report from the recorded run (CLAIMS.md, the orphan-claim step).

    python3 scripts/draft_report.py out/runs/<run> out/eval/results-<stamp>.json out/proposals/<id>.json

The draft is saved unedited in out/claims/. Its sentences are then traced, one by one, in CLAIMS.md:
every claim with no record behind it is an orphan and is removed from what the README says.
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
from js5 import claude  # noqa: E402
from js5.common import dumps, load_json, make_policy, stamp  # noqa: E402


def main(run_dir, eval_file, proposal_file):
    run = load_json(os.path.join(run_dir, "run.json"))
    ev = load_json(eval_file)
    prop = load_json(proposal_file)
    data = {"run": {"mode": run["mode"], "boards": [{k: b.get(k) for k in ("key", "status", "postings")} for b in run["boards"]],
                    "summary": run["summary"]},
            "evaluation_set": ev["summary"] | {"mode": ev["mode"]},
            "proposal": {"id": prop["proposal_id"], "items": [{k: i[k] for k in ("title", "location", "eligibility", "flags")}
                                                              | {"liveness_t0": i["liveness_t0"]["status"]} for i in prop["items"]],
                         "expires_utc": prop["expires_utc"]}}
    rec = claude.call(claude.fill("prompts/draft_report_v1.md", DATA=json.dumps(data, indent=1, ensure_ascii=False)))
    rec.update(prompt="prompts/draft_report_v1.md", inputs=[os.path.relpath(p, HERE) for p in (run_dir, eval_file, proposal_file)])
    try:
        rec["parsed"] = claude.parse_json_reply(rec["raw"])
    except (ValueError, TypeError):
        rec["parsed"] = None
    dest = os.path.join(HERE, "out", "claims", f"claude-draft-report-{stamp()}.json")
    make_policy().write_bytes(dest, dumps(rec))
    print((rec.get("parsed") or {}).get("report") or rec.get("raw"))
    print("saved", os.path.relpath(dest, HERE))


if __name__ == "__main__":
    main(*sys.argv[1:4])
