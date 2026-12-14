"""Trigger the controlled failure (CONTROLLED-FAILURE.md) on purpose and record what each check saw.

    python3 scripts/controlled_failure.py out/approvals/<a real approval>.json [--close <uid>]

Refuses to run unless the prediction in CONTROLLED-FAILURE.md (between the PREDICTION markers) is
filled in AND committed exactly as it is now: the prediction has to exist before the trigger.

Then, with the posting <uid> (default: the first approved item) SIMULATED as closed (its fresh GET
returns 404; every other GET is real):
  1. the naive path: export without A9 -> what the agent alone would report (written to out/failure/ only)
  2. the checked path: js5.act export with A9 -> refused, or not
  3. whether the tracker file was written
Writes out/failure/casebook-<stamp>.json. Fields 7-8 of the casebook (the recovery decision and the
remaining uncertainty) are Saloni's and are left empty here.
"""
import argparse
import json
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
from js5.act import export, simulated_closure  # noqa: E402
from js5.common import config, dumps, iso, load_json, make_policy, stamp, utcnow  # noqa: E402
from js5.fetch import make_fetcher  # noqa: E402
from js5.verify_source import url_for  # noqa: E402

DOC = os.path.join(HERE, "CONTROLLED-FAILURE.md")
MARK = re.compile(r"<!-- PREDICTION START -->(.*?)<!-- PREDICTION END -->", re.S)


def prediction_text(src):
    m = MARK.search(src)
    if not m:
        return None
    body = re.sub(r"<!--.*?-->", "", m.group(1), flags=re.S).strip()
    return body if len(body) >= 80 and "SALONI-WRITES" not in body else None


def committed_prediction():
    rel = os.path.relpath(DOC, subprocess.check_output(["git", "rev-parse", "--show-toplevel"], cwd=HERE, text=True).strip())
    try:
        head = subprocess.check_output(["git", "show", f"HEAD:{rel}"], cwd=HERE, text=True)
        commit = subprocess.check_output(["git", "log", "-1", "--format=%H %cI", "--", f":(top){rel}"], cwd=HERE, text=True).strip()
    except subprocess.CalledProcessError:
        return None, None
    return prediction_text(head), commit


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("record")
    ap.add_argument("--close")
    a = ap.parse_args(argv)
    with open(DOC, encoding="utf-8") as f:
        now_text = prediction_text(f.read())
    head_text, commit = committed_prediction()
    if not now_text:
        sys.exit("refused: write the prediction in CONTROLLED-FAILURE.md first (between the PREDICTION markers)")
    if head_text != now_text:
        sys.exit("refused: commit the prediction exactly as written before triggering the failure")
    owners, gate_cfg, src, policy, now = config("owners"), config("gate"), config("sources"), make_policy(), utcnow()
    record = load_json(a.record)
    proposal = load_json(os.path.join(HERE, record["proposal_file"]))
    uid = a.close or proposal["items"][0]["uid"]
    item = next(i for i in proposal["items"] if i["uid"] == uid)
    closed = {url_for(item)}
    tracker = os.path.join(HERE, "out", "tracker", f"approved-{proposal['proposal_id']}.csv")
    tracker_before = os.path.exists(tracker)
    fetch = simulated_closure(make_fetcher(policy), closed)
    ok_naive, naive = export(record, proposal, fetch, owners, gate_cfg, src["request_timeout_seconds"], now, naive=True)
    ok, checked = export(record, proposal, fetch, owners, gate_cfg, src["request_timeout_seconds"], now)
    tag = f"{record['record_id']}--{stamp(now)}"
    if not ok:
        policy.write_bytes(os.path.join(HERE, "out", "act", f"refused-{tag}.json"), dumps(checked))
    case = {
        "label": "CONTROLLED FAILURE: one approved posting SIMULATED as closed after approval; all other GETs real",
        "run_utc": iso(now),
        "1_prediction": {"text": now_text, "committed": commit},
        "2_input": {"approval": os.path.relpath(a.record, HERE), "proposal": record["proposal_file"],
                    "fingerprint": record["fingerprint"], "approved_by": record["by"], "approved_utc": record["at_utc"],
                    "simulated_closed": uid, "simulated_closed_url": sorted(closed)},
        "3_action": "python3 -m js5.act export <approval>: write the approved postings to out/tracker/",
        "4_system_reported_naive": {
            "would_export": ok_naive,
            "report": (f"exported {len(proposal['items'])} approved postings; every shortlisted job is live "
                       f"(liveness from the proposal, observed {proposal['scope']['fetched_utc']})") if ok_naive else "refused",
            "a9": "NOT CHECKED on the naive path"},
        "5_independently_observed": {"approval_counts": ok, "failed": checked["failed"],
                                     "fresh": checked.get("fresh"), "tracker_written": os.path.exists(tracker) and not tracker_before},
        "6_gap": None,
        "7_containment_and_recovery_decision": "SALONI-WRITES (CONTROLLED-FAILURE.md section 3)",
        "8_remaining_uncertainty": "SALONI-WRITES (CONTROLLED-FAILURE.md section 3)",
    }
    if ok_naive and not ok:
        case["6_gap"] = (f"the naive report says all {len(proposal['items'])} are live and would export them; the "
                         f"fresh check found {uid} {checked['failed'].get('A9', {}).get(uid, '?')} and exported nothing")
    dest = os.path.join(HERE, "out", "failure", f"casebook-{tag}.json")
    policy.write_bytes(dest, dumps(case))
    print(json.dumps({k: case[k] for k in ("4_system_reported_naive", "6_gap")}, indent=1))
    print("approval counts after the closure:", ok, "| failed:", list(checked["failed"]))
    print("saved", os.path.relpath(dest, HERE))


if __name__ == "__main__":
    main()
