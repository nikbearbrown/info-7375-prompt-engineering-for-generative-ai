"""The human gate (APPROVAL.md sections 4, 5 and 7). New in JS5.

    python3 -m js5.gate show    out/proposals/<id>.json
    python3 -m js5.gate decide  out/proposals/<id>.json --decision approve --by "Saloni M" \
                                --reviewed <first 12 characters of the fingerprint shown> --reason "..."
    python3 -m js5.gate verify  out/approvals/<record>.json [--offline]
    python3 -m js5.gate revoke  out/approvals/<record>.json --by "Saloni M" --reason "..."

A decision needs --reviewed: the reviewer types the start of the fingerprint the sheet showed, so a
yes is bound to the list the person actually read. Every decision is appended to out/decisions.jsonl.

A proposal with a recorded refusal can never be approved (APPROVAL.md section 5). The refusal is read
from the decision history on disk (out/decisions.jsonl and out/approvals/<id>--refuse--*.json), which
this module only reads and appends to; it never edits or deletes an earlier record.
"""
import argparse
import json
import os
import sys

from js5.common import (HERE, OUT, config, dumps, iso, load_json, parse_iso, paused, sha256_file, stamp,
                        utcnow)
from js5.fingerprint import fingerprint
from js5.verify_source import a9_failures

DECISIONS = ("approve", "refuse", "defer", "escalate")
REVOCATIONS = os.path.join(OUT, "approvals", "revocations.jsonl")
DECISIONS_LOG = os.path.join(OUT, "decisions.jsonl")
APPROVALS_DIR = os.path.join(OUT, "approvals")


class GateRefused(Exception):
    def __init__(self, reasons):
        super().__init__("; ".join(reasons))
        self.reasons = reasons


def _eval_problem(proposal):
    ref = proposal.get("eval_ref")
    if not ref:
        return "no evaluation result for these rules (run python3 -m js5.evaluate first)"
    path = os.path.join(HERE, ref["file"])
    if not os.path.exists(path):
        return f"evaluation file {ref['file']} is missing"
    if sha256_file(path) != ref["sha256"]:
        return f"evaluation file {ref['file']} changed after the proposal was made"
    sc = proposal["scope"]
    if (ref["filter_version"], ref["eligibility_version"]) != (sc["filter_version"], sc["eligibility_version"]):
        return "evaluation ran with different rules from the proposal"
    cur = current_versions()
    if (sc["filter_version"], sc["eligibility_version"]) != cur:
        return f"proposal was made with rules {sc['filter_version']}/{sc['eligibility_version']}, current rules are {cur[0]}/{cur[1]}"
    return None


def current_versions():
    from js5.filter import load_filter
    return load_filter()["filter_version"], config("eligibility")["eligibility_version"]


def auto_outcome(proposal, owners, gate_cfg, now, pause_file=None):
    """What the gate says before any person looks: refuse / defer / escalate / ready (APPROVAL.md section 5)."""
    refuse, defer, escalate = [], [], []
    why = paused(pause_file) if pause_file else paused()
    if why:
        refuse.append(f"agent paused: {why}")
    if fingerprint(proposal) != proposal.get("fingerprint"):
        refuse.append("proposal changed after it was written (fingerprint differs)")
    if now >= parse_iso(proposal["expires_utc"]):
        refuse.append(f"proposal expired at {proposal['expires_utc']}")
    ev = _eval_problem(proposal)
    if ev:
        refuse.append(ev)
    n = gate_cfg["attention_budget_items"]
    if len(proposal["items"]) > n:
        defer.append(f"{len(proposal['items'])} items > attention budget {n}")
    unknown = [it["uid"] for it in proposal["items"] if it["liveness_t0"]["status"] != "live"]
    if unknown:
        defer.append(f"liveness not established for {len(unknown)} item(s): {unknown[:3]}")
    rate = (proposal.get("live_run") or {}).get("skip_rate")
    if rate is not None and rate < gate_cfg["min_live_skip_rate"]:
        defer.append(f"the run skipped only {rate:.0%} of what it evaluated (< {gate_cfg['min_live_skip_rate']:.0%})")
    esc = [it["uid"] for it in proposal["items"] if it["eligibility"] == "escalate"]
    if esc:
        who = owners["escalation"]["work-authorization-ambiguous"]
        escalate.append(f"{len(esc)} item(s) need {who}: {esc}")
    if refuse:
        return "refuse", refuse + defer + escalate
    if escalate:
        return "escalate", escalate + defer
    if defer:
        return "defer", defer
    return "ready", []


def refusals(proposal_id, log=None, approvals_dir=None):
    """Recorded refusals of one proposal, from the decision history: [(at_utc, record_id), ...], oldest first.

    Reads both out/decisions.jsonl (lines with decision "refuse" and result "recorded") and the refuse record
    files in out/approvals/, so either one alone is enough. Read only."""
    log = DECISIONS_LOG if log is None else log
    approvals_dir = APPROVALS_DIR if approvals_dir is None else approvals_dir
    found = {}
    if os.path.exists(log):
        with open(log, encoding="utf-8") as f:
            for line in f:
                if not line.strip():
                    continue
                d = json.loads(line)
                if d.get("proposal_id") == proposal_id and d.get("decision") == "refuse" and d.get("result") == "recorded":
                    found[d["record_id"]] = d.get("at_utc", "")
    prefix = f"{proposal_id}--refuse--"
    if os.path.isdir(approvals_dir):
        for name in os.listdir(approvals_dir):
            if name.startswith(prefix) and name.endswith(".json"):
                d = load_json(os.path.join(approvals_dir, name))
                if d.get("proposal_id") == proposal_id and d.get("decision") == "refuse":
                    found[d["record_id"]] = d.get("at_utc", "")
    return sorted((at, rid) for rid, at in found.items())


def refused_message(proposal_id, refs):
    return (f"cannot approve: proposal {proposal_id} was refused ({', '.join(rid for _, rid in refs)}). "
            "A refused proposal cannot be approved later (APPROVAL.md section 5); make a new proposal with js5.propose")


def make_decision(proposal, decision, by, reason, owners, gate_cfg, now, reviewed_prefix=None, pause_file=None,
                  history=None):
    """history: the proposal's recorded refusals as refusals() returns them; None reads them from disk."""
    if decision not in DECISIONS:
        raise GateRefused([f"unknown decision {decision!r}"])
    if by not in owners["approvers"]:
        raise GateRefused([f"{by!r} is not allowed to decide (config/owners.json approvers: {owners['approvers']})"])
    if not reason or not reason.strip():
        raise GateRefused(["a decision needs a reason in the decider's words"])
    if reviewed_prefix is not None and not proposal["fingerprint"].startswith(reviewed_prefix.strip().lower()):
        raise GateRefused([f"you reviewed {reviewed_prefix!r}, but this proposal is {proposal['fingerprint'][:12]}: "
                           "a yes covers only the list that was read"])
    if decision == "approve":
        refs = refusals(proposal["proposal_id"]) if history is None else history
        if refs:
            raise GateRefused([refused_message(proposal["proposal_id"], refs)])
    auto, reasons = auto_outcome(proposal, owners, gate_cfg, now, pause_file)
    if decision == "approve" and auto != "ready":
        raise GateRefused([f"cannot approve: the gate says {auto}"] + reasons)
    rec = {"record_id": f"{proposal['proposal_id']}--{decision}--{stamp(now)}", "proposal_id": proposal["proposal_id"],
           "proposal_file": f"out/proposals/{proposal['proposal_id']}.json", "fingerprint": proposal["fingerprint"],
           "decision": decision, "by": by, "at_utc": iso(now), "reason": reason.strip(),
           "items_reviewed": sorted(it["uid"] for it in proposal["items"]),
           "gate_said_before_person": {"outcome": auto, "reasons": reasons},
           "valid_until": proposal["expires_utc"] if decision == "approve" else None}
    if decision == "escalate":
        rec["escalated_to"] = owners["escalation"]["work-authorization-ambiguous"]
    return rec


def revoked_ids(path=REVOCATIONS):
    if not os.path.exists(path):
        return set()
    with open(path, encoding="utf-8") as f:
        return {json.loads(line)["record_id"] for line in f if line.strip()}


def check_approval(record, proposal, owners, gate_cfg, now, fresh=None, revoked=None, pause_file=None, refused=None):
    """APPROVAL.md section 4: every condition, by name. counts is True only if none failed.

    refused: the proposal's recorded refusals as refusals() returns them; None reads them from disk."""
    failed = {}
    if record.get("decision") != "approve":
        failed["A1"] = f"decision is {record.get('decision')!r}, not approve"
    else:
        refs = refusals(proposal["proposal_id"]) if refused is None else refused
        if refs:
            failed["A1"] = refused_message(proposal["proposal_id"], refs).replace("cannot approve: ", "approval does not count: ")
    if record.get("by") not in owners["approvers"]:
        failed["A2"] = f"{record.get('by')!r} is not in approvers {owners['approvers']}"
    fp = fingerprint(proposal)
    if fp != record.get("fingerprint"):
        failed["A3"] = f"proposal fingerprint is now {fp[:12]}, the approval was for {str(record.get('fingerprint'))[:12]}"
    if now >= parse_iso(proposal["expires_utc"]):
        failed["A4"] = f"expired at {proposal['expires_utc']}"
    why = paused(pause_file) if pause_file else paused()
    if why or record.get("record_id") in (revoked if revoked is not None else revoked_ids()):
        failed["A5"] = f"agent paused: {why}" if why else "approval was revoked"
    uids = sorted(it["uid"] for it in proposal["items"])
    if record.get("items_reviewed") != uids:
        failed["A6"] = "the items reviewed are not the items in the proposal"
    elif len(uids) > gate_cfg["attention_budget_items"]:
        failed["A6"] = f"{len(uids)} items > attention budget {gate_cfg['attention_budget_items']}"
    esc = [it["uid"] for it in proposal["items"] if it["eligibility"] == "escalate"]
    if esc:
        failed["A7"] = f"open escalation: {esc}"
    ev = _eval_problem(proposal)
    if ev:
        failed["A8"] = ev
    if fresh is None:
        failed["A9"] = "not checked at the time of use (no fresh GETs)"
    else:
        bad = a9_failures(fresh, proposal["items"])
        if bad:
            failed["A9"] = bad
    return {"counts": not failed, "failed": failed, "checked_utc": iso(now)}


# -- CLI -------------------------------------------------------------------------------------------

def sheet(proposal, owners, gate_cfg, now):
    auto, reasons = auto_outcome(proposal, owners, gate_cfg, now)
    lines = [f"PROPOSAL {proposal['proposal_id']}", f"fingerprint: {proposal['fingerprint']}",
             f"  (to decide, type --reviewed {proposal['fingerprint'][:12]})",
             f"scope: {proposal['scope']['boards']} fetched {proposal['scope']['fetched_utc']}; "
             f"filter v{proposal['scope']['filter_version']}, eligibility v{proposal['scope']['eligibility_version']}",
             f"expires: {proposal['expires_utc']}", f"live run: {proposal.get('live_run')}",
             f"gate before you look: {auto} {reasons}", ""]
    ref = proposal.get("eval_ref") or {}
    leaks = {k: v for k, v in (ref.get("leaks_by_category") or {}).items() if v}
    if leaks:
        lines += [f"KNOWN BLIND SPOTS (evaluation set leaked these; check each item by hand): {leaks}", ""]
    for i, it in enumerate(proposal["items"], 1):
        lines += [f"{i}. {it['title']}  [{it['location']}]  score {it['score']}",
                  f"   {it['url']}",
                  f"   eligibility: {it['eligibility']} {it['eligibility_reasons']}  flags: {it['flags']}",
                  f"   liveness at T0: {it['liveness_t0']['status']} ({it['liveness_t0']['check']})"]
    return "\n".join(lines)


def _write(policy, path, obj):
    policy.write_bytes(path, dumps(obj))


def _append(policy, path, obj):
    old = b""
    if os.path.exists(path):
        with open(path, "rb") as f:
            old = f.read()
    policy.write_bytes(path, old + (json.dumps(obj, ensure_ascii=False) + "\n").encode())


def main(argv=None):
    from js5.common import make_policy
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("show"); s.add_argument("proposal")
    d = sub.add_parser("decide"); d.add_argument("proposal"); d.add_argument("--decision", required=True, choices=DECISIONS)
    d.add_argument("--by", required=True); d.add_argument("--reason", required=True); d.add_argument("--reviewed", required=True)
    v = sub.add_parser("verify"); v.add_argument("record"); v.add_argument("--offline", action="store_true")
    r = sub.add_parser("revoke"); r.add_argument("record"); r.add_argument("--by", required=True); r.add_argument("--reason", required=True)
    a = ap.parse_args(argv)
    owners, gate_cfg, now, policy = config("owners"), config("gate"), utcnow(), make_policy()
    if a.cmd == "show":
        print(sheet(load_json(a.proposal), owners, gate_cfg, now))
        return 0
    if a.cmd == "decide":
        prop = load_json(a.proposal)
        try:
            rec = make_decision(prop, a.decision, a.by, a.reason, owners, gate_cfg, now, a.reviewed)
        except GateRefused as e:
            _append(policy, os.path.join(OUT, "decisions.jsonl"),
                    {"at_utc": iso(now), "proposal_id": prop["proposal_id"], "attempted": a.decision, "by": a.by,
                     "result": "REFUSED BY GATE", "reasons": e.reasons})
            print("GATE REFUSED:\n- " + "\n- ".join(e.reasons))
            return 2
        path = os.path.join(OUT, "approvals", rec["record_id"] + ".json")
        _write(policy, path, rec)
        _append(policy, os.path.join(OUT, "decisions.jsonl"), dict(rec, result="recorded"))
        print(f"recorded {a.decision}: {os.path.relpath(path, HERE)}")
        return 0
    if a.cmd == "verify":
        rec = load_json(a.record)
        prop = load_json(os.path.join(HERE, rec["proposal_file"]))
        fresh = None
        if not a.offline:
            from js5.fetch import make_fetcher
            from js5.verify_source import fresh as fresh_check
            fresh = fresh_check(prop["items"], make_fetcher(policy), config("sources")["request_timeout_seconds"],
                                {"gets": gate_cfg["fresh_gets_per_verify"]})
        res = check_approval(rec, prop, owners, gate_cfg, now, fresh)
        res["fresh"] = fresh
        _write(policy, os.path.join(OUT, "verify", f"{rec['record_id']}--{stamp(now)}.json"), res)
        print(json.dumps({"counts": res["counts"], "failed": res["failed"]}, indent=1))
        return 0 if res["counts"] else 2
    if a.cmd == "revoke":
        rec = load_json(a.record)
        if a.by not in owners["approvers"] + owners["pausers"]:
            print(f"refused: {a.by!r} may not revoke")
            return 2
        _append(policy, REVOCATIONS, {"record_id": rec["record_id"], "by": a.by, "reason": a.reason, "at_utc": iso(now)})
        print(f"revoked {rec['record_id']}")
        return 0


if __name__ == "__main__":
    sys.exit(main())
