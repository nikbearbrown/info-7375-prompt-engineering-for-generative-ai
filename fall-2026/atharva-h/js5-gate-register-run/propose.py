"""Make a proposal: one fresh collection of the 14 configured boards, filter v1.2, the gate's assessment of
every keep, and the fingerprinted proposal (APPROVAL.md s1, s3, s4).

    python3 propose.py            live: GET requests to the three allow-listed board APIs only

Writes runs/<UTC>_proposal/: raw/ (the saved responses), verdicts.json, proposal.json, proposal.md,
run.json, and trace.jsonl. It decides nothing: every item is offered, refused, or deferred for Atharva's
sitting (gate.py review). No posting is dropped silently. Refused and deferred items are listed with
their reasons.
"""
import json
import os
import sys

import filter as F
import gate
import snapshot
from policy import Policy
from tracing import Trace, TracingTools

HERE = os.path.dirname(os.path.abspath(__file__))


def make_proposal(tools, trace, boards, reference_counts, now=gate.utc_now, sleep=None):
    gate.check_normalization_pin()
    gate.check_not_paused(tools, "before collection")
    t = now()
    run_id = t.strftime("%Y-%m-%dT%H%M%SZ") + "_proposal"
    run_dir = f"runs/{run_id}"
    tools.make_run_dir(run_dir)
    snap = gate.collect_boards(tools, trace, run_dir, boards, reference_counts, sleep=sleep, now=now)
    scope = gate.scope_of(run_id, boards, gate.iso(t))
    by_key = {snapshot.board_key(b): b for b in boards}
    verdicts, items = {}, []
    for key, entry in snap.items():
        if entry["status"] not in ("ok", "suspect"):
            continue
        for p in entry["postings"]:
            v = F.evaluate(p, gate.FILTER_VERSION)
            verdicts[p["key"]] = v
            if v["verdict"] != "keep":
                continue
            ctx = gate.evidence_context(tools, p, entry, by_key[key]["system"])
            items.append(gate.build_item(p, v, ctx, scope, entry["fetched_utc"], entry["raw"], entry["sha256"]))
    items.sort(key=lambda i: i["key"])
    proposal = {"scope": scope, "items": items,
                "proposal_fingerprint": gate.proposal_fingerprint(scope, items),
                "board_counts": {k: len(e["ids"]) for k, e in snap.items() if e.get("ids") is not None},
                "boards": {k: {"status": e["status"], "reason": e.get("reason") or e.get("suspect_reason"),
                               "fetched_utc": e.get("fetched_utc"), "raw": e.get("raw"), "raw_sha256": e.get("sha256"),
                               "postings": len(e["ids"]) if e.get("ids") is not None else None} for k, e in snap.items()}}
    evaluated = len(verdicts)
    rejected = sum(1 for v in verdicts.values() if v["verdict"] == "reject")
    outs = [i["material"]["gate_output"] for i in items]
    rates = {"filter": {"rejected": rejected, "evaluated": evaluated},
             "gate": {"refused": outs.count("refuse"), "evaluated": len(items),
                      "deferred": outs.count("defer"), "offered": outs.count("offer")}}
    run = {"run_id": run_id, "started_utc": gate.iso(t), "finished_utc": gate.iso(now()),
           "filter_version": gate.FILTER_VERSION, "gate_version": gate.GATE_VERSION,
           "normalization": gate.NORMALIZATION, "rates": rates,
           "boards_ok": sum(1 for e in snap.values() if e["status"] == "ok"),
           "boards_suspect": sorted(k for k, e in snap.items() if e["status"] == "suspect"),
           "boards_failed": sorted(k for k, e in snap.items() if e["status"] == "failed"),
           "proposal_fingerprint": proposal["proposal_fingerprint"]}
    tools.write_text(f"{run_dir}/verdicts.json", json.dumps(verdicts, indent=1, sort_keys=True))
    tools.write_text(f"{run_dir}/proposal.json", json.dumps(proposal, indent=1, sort_keys=True, ensure_ascii=False))
    tools.write_text(f"{run_dir}/proposal.md", render(proposal, run))
    tools.write_text(f"{run_dir}/run.json", json.dumps(run, indent=1, sort_keys=True))
    tools.write_text(f"{run_dir}/trace.jsonl", trace.jsonl())
    return run_dir, proposal, run


def render(proposal, run):
    r = run["rates"]
    out = [f"# Proposal {run['run_id']}", "",
           f"- **Proposal fingerprint:** `{proposal['proposal_fingerprint']}`",
           f"- **Scope:** {len(proposal['scope']['boards'])} boards, run `{run['run_id']}`, collected {proposal['scope']['collected_utc']}",
           f"- **Boards:** {run['boards_ok']} ok; suspect {run['boards_suspect'] or 'none'}; failed {run['boards_failed'] or 'none'}",
           f"- **Filter v{run['filter_version']}:** rejected {r['filter']['rejected']} of {r['filter']['evaluated']} evaluated",
           f"- **Gate v{run['gate_version']}:** refused {r['gate']['refused']} of {r['gate']['evaluated']} evaluated; "
           f"deferred {r['gate']['deferred']}; offered {r['gate']['offered']} (deferrals are not skips)",
           f"- **Each item expires** {gate.EXPIRY_HOURS} hours after its board's successful fetch, or sooner (APPROVAL.md s1).",
           "- **Nothing here is approved.** Approval happens only in Atharva's sitting: `python3 gate.py review " + f"runs/{run['run_id']}`.", "",
           "| Posting | Location | Score | Gate | Reasons | Sponsorship | Pay | Expires |", "|---|---|---|---|---|---|---|---|"]
    for i in proposal["items"]:
        m = i["material"]
        spon, pay = m["labels"]["sponsorship"], m["labels"]["pay"]
        amounts = ", ".join(a["quote"] for a in pay.get("amounts", [])) or pay["status"]
        out.append(f"| {m['title']} (`{i['key']}`) | {m['location']} | {m['score']} | **{m['gate_output']}** | "
                   f"{'; '.join(m['gate_reasons']) or '—'} | {spon['status']} | {amounts} | {m['expires_utc']} |")
    return "\n".join(out) + "\n"


def main():
    policy = Policy(root=HERE)
    trace = Trace()
    tools = TracingTools(policy, trace)
    boards = json.load(open(os.path.join(HERE, "config", "boards.json")))["boards"]
    counts = json.load(open(os.path.join(HERE, "config", "reference_counts.json")))["counts"]
    try:
        run_dir, proposal, run = make_proposal(tools, trace, boards, counts)
    except gate.GateError as e:
        print(f"propose: {e}")
        return 1
    print(json.dumps({"run": run_dir, "rates": run["rates"], "boards_failed": run["boards_failed"],
                      "boards_suspect": run["boards_suspect"], "proposal_fingerprint": run["proposal_fingerprint"]}, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
