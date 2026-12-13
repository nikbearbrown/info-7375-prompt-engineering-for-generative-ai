"""The one action an approval allows (APPROVAL.md section 1): write the approved postings to a local
tracker file for Saloni to apply to BY HAND. New in JS5. Nothing here applies, emails or posts.

    python3 -m js5.act export out/approvals/<record>.json
    python3 -m js5.act export <record> --simulate-closed <uid>   # SIMULATED: that posting's fresh GET returns 404
    python3 -m js5.act export <record> --naive                   # what the agent would do WITHOUT A9; writes only
                                                                 # to out/failure/, never to the tracker

export runs check_approval with fresh GETs first (A9). If the approval does not count it writes
out/act/refused-<record>-<stamp>.json and no tracker row at all (no partial export).
"""
import argparse
import csv
import io
import json
import os
import sys

from js5.common import HERE, OUT, config, dumps, iso, load_json, stamp, utcnow
from js5.fetch import FetchResult, make_fetcher
from js5.gate import check_approval
from js5.pii import scrub
from js5.verify_source import fresh as fresh_check, url_for

COLUMNS = ["uid", "title", "location", "url", "approved_by", "record_id", "fingerprint", "verified_utc"]


def tracker_csv(items, record, verified_utc):
    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=COLUMNS)
    w.writeheader()
    for it in items:
        w.writerow({"uid": it["uid"], "title": scrub(it["title"]), "location": scrub(it.get("location")),
                    "url": it["url"], "approved_by": record["by"], "record_id": record["record_id"],
                    "fingerprint": record["fingerprint"], "verified_utc": verified_utc})
    return buf.getvalue().encode("utf-8")


def simulated_closure(real_fetch, closed_urls):
    def fetch(url, timeout):
        if url in closed_urls:
            return FetchResult(404, b"", None)
        return real_fetch(url, timeout)
    return fetch


def export(record, proposal, fetch, owners, gate_cfg, timeout, now, naive=False):
    """Returns (ok, result). naive=True skips A9 and is used ONLY to show what would have happened."""
    if naive:
        res = check_approval(record, proposal, owners, gate_cfg, now, fresh={
            it["uid"]: {"status": "live", "changed": [], "why": "NOT CHECKED (naive path)"} for it in proposal["items"]})
        res["naive"] = True
        return res["counts"], res
    fresh = fresh_check(proposal["items"], fetch, timeout, {"gets": gate_cfg["fresh_gets_per_verify"]})
    res = check_approval(record, proposal, owners, gate_cfg, now, fresh)
    res["fresh"] = fresh
    return res["counts"], res


def main(argv=None):
    from js5.common import make_policy
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    e = sub.add_parser("export")
    e.add_argument("record")
    e.add_argument("--simulate-closed", nargs="*", default=[], help="SIMULATED: these uids' fresh GET returns 404")
    e.add_argument("--naive", action="store_true", help="skip A9; output goes to out/failure/ only")
    a = ap.parse_args(argv)
    owners, gate_cfg, src, policy, now = config("owners"), config("gate"), config("sources"), make_policy(), utcnow()
    record = load_json(a.record)
    proposal = load_json(os.path.join(HERE, record["proposal_file"]))
    fetch = make_fetcher(policy)
    sim = []
    if a.simulate_closed:
        by_uid = {it["uid"]: it for it in proposal["items"]}
        sim = [url_for(by_uid[u]) for u in a.simulate_closed]
        fetch = simulated_closure(fetch, set(sim))
    ok, res = export(record, proposal, fetch, owners, gate_cfg, src["request_timeout_seconds"], now, naive=a.naive)
    res.update(record_id=record["record_id"], simulated_closed=a.simulate_closed, simulated_closed_urls=sim,
               mode=("NAIVE (A9 skipped)" if a.naive else "checked") + ("; SIMULATED closure" if sim else ""))
    tag = f"{record['record_id']}--{stamp(now)}"
    if a.naive:
        claim = (f"exported {len(proposal['items'])} approved postings; every shortlisted job is live "
                 f"(liveness from the proposal, observed {proposal['scope']['fetched_utc']})")
        res["system_reported"] = claim if ok else "refused"
        policy.write_bytes(os.path.join(OUT, "failure", f"naive-{tag}.json"), dumps(res))
        if ok:
            policy.write_bytes(os.path.join(OUT, "failure", f"naive-tracker-{tag}.csv"),
                               tracker_csv(proposal["items"], record, "NOT VERIFIED"))
        print(json.dumps({"naive": True, "would_export": ok, "system_reported": res["system_reported"]}, indent=1))
        return 0
    if not ok:
        policy.write_bytes(os.path.join(OUT, "act", f"refused-{tag}.json"), dumps(res))
        print(json.dumps({"exported": False, "failed": res["failed"]}, indent=1))
        return 2
    path = os.path.join(OUT, "tracker", f"approved-{proposal['proposal_id']}.csv")
    policy.write_bytes(path, tracker_csv(proposal["items"], record, iso(now)))
    policy.write_bytes(os.path.join(OUT, "act", f"exported-{tag}.json"), dumps(res))
    print(json.dumps({"exported": True, "tracker": os.path.relpath(path, HERE), "items": len(proposal["items"])}, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
