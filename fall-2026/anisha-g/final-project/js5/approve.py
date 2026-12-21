"""Step 1, the real gate. Builds the proposal (the shortlist filter v1.2 keeps from the run's listed postings), checks each
shortlisted posting LIVE now by direct GET (allow-listed, no redirects), records the approval given on the command line,
and runs the gate with my must-skip list (eval/candidates.md, frozen).
Usage: python3 -m js5.approve --run dec13 --approver <name> [--only ID ID ...]
  --only narrows the proposal to the listed ids (a new proposal, so a new fingerprint).
Writes out/<run>/proposal*.json, out/<run>/live_at_approval*.json, out/<run>/gate_decision*.json; appends state/approvals.jsonl."""
import argparse, getpass, gzip, json, sys
from datetime import datetime
from zoneinfo import ZoneInfo
from pathlib import Path
from js4.filter import load_filter, evaluate
from js4.policy import Policy
from js4.fetch import make_fetch
from js4 import liveness
from js5 import gate, labels, io



def build(run, only=None):
    today = {}
    for w in "AB":
        with gzip.open(f"data/{run}/corpus_{w}.jsonl.gz", "rt", encoding="utf-8") as f:
            for line in f: p = json.loads(line); today[p["id"]] = p
    cfg = load_filter("filters/filter_v1.2.json")
    kept = sorted((evaluate(p, cfg) for p in today.values()), key=lambda d: (-d["score"], d["id"]))
    ids = [d["id"] for d in kept if d["status"] == "kept"]
    if only: ids = [i for i in ids if i in set(only)]
    summ = {}
    for w in "AB": summ.update(json.loads(Path(f"data/{run}/summary_{w}.json").read_text())["boards"])
    finished = json.loads(Path(f"data/{run}/summary_A.json").read_text())["finished"]
    run_date = datetime.fromisoformat(finished).astimezone(ZoneInfo("America/New_York")).date().isoformat()   # the course's time zone (ET)
    return {"run": run, "run_date": run_date, "scope": sorted(summ), "narrowed_to": only or None,
            "postings": [{k: today[i].get(k) for k in ("id", "title", "location", "text", "url")} for i in ids]}


def confirm(fp, answer):
    """Review finding #1 (Anisha, d3dce4c): the approval comes AFTER the proposal is shown, and binds to it: only
    "APPROVE <first 8 characters of the shown fingerprint>" counts. REFUSE and DEFER are recorded as my decision."""
    a = (answer or "").strip().split()
    if not a: return None
    if a[0].upper() in ("REFUSE", "DEFER") and len(a) == 1: return a[0].upper()
    if a[0].upper() == "APPROVE" and len(a) == 2 and a[1].lower() == fp[:8]: return "APPROVE"
    return None


def revoked_list():
    p = Path("state/revoked.jsonl")
    return [json.loads(l) for l in p.read_text().splitlines() if l.strip()] if p.exists() else []


def main(argv=None):
    ap = argparse.ArgumentParser(); ap.add_argument("--run", required=True); ap.add_argument("--approver", required=True)
    ap.add_argument("--only", nargs="*"); a = ap.parse_args(argv)
    # FINAL (JS5 grader: "the approver is a typed name with no check of who typed it"): the typed name must match the
    # macOS login it belongs to. Still weak (anyone at my unlocked laptop passes); see the sign-off's "Not checked".
    ACCOUNTS = {"Anisha": "anishagaikar"}
    if ACCOUNTS.get(a.approver) != getpass.getuser():
        print(f"APPROVAL REFUSED: approver '{a.approver}' is not the person logged in ('{getpass.getuser()}'); nothing recorded"); return 2
    tag = "_narrowed" if a.only else ""
    prop = build(a.run, a.only); prop["fingerprint"] = gate.fingerprint(prop)
    Path(f"out/{a.run}").mkdir(parents=True, exist_ok=True)
    io.write(f"out/{a.run}/proposal{tag}.json", json.dumps(prop, indent=1, ensure_ascii=False))
    print(f"PROPOSAL ({a.run}, {prop['run_date']}, {len(prop['scope'])} boards): {len(prop['postings'])} postings, fingerprint {prop['fingerprint'][:16]}…")
    for p in prop["postings"]: print(f"  - {p['title']} | {p['location']} | {p['id']}")
    pol = Policy(Path(".")); lc = liveness.check_all([p["id"] for p in prop["postings"]], make_fetch(pol, follow_redirects=False), 30)
    live = {x["id"]: x for x in lc}
    io.write(f"out/{a.run}/live_at_approval{tag}.json", json.dumps(lc, indent=1))
    for x in lc: print(f"  live check {x['id']}: HTTP {x['http']} -> {x['result']} at {x['at']}")
    print(f"\nYou are deciding on EXACTLY the {len(prop['postings'])} posting(s) above, fingerprint {prop['fingerprint'][:8]}.")
    ans = input(f"Type  APPROVE {prop['fingerprint'][:8]}  or  REFUSE  or  DEFER : ")
    choice = confirm(prop["fingerprint"], ans)
    now = datetime.now().astimezone().isoformat(timespec="seconds")
    if choice is None:
        print(f"NOT AN APPROVAL: '{ans.strip()}' does not confirm fingerprint {prop['fingerprint'][:8]}; nothing recorded"); return 2
    if choice != "APPROVE":
        io.append("state/human_decisions.jsonl", json.dumps({"approver": a.approver, "decision": choice, "at": now, "fingerprint": prop["fingerprint"], "run": a.run}) + "\n")
        print(f"MY DECISION recorded: {choice} at {now}; no approval, the gate is not asked"); return 0
    appr = gate.approve(prop, a.approver, now)
    io.append("state/approvals.jsonl", json.dumps({**appr, "proposal_file": f"out/{a.run}/proposal{tag}.json"}) + "\n")
    rows, h = labels.load(which="dev"); rows2, h2 = labels.load(which="heldout")          # FINAL: both sets
    must_skip = {r["id"] for r in rows + rows2 if r["must_skip"]}; h = f"dev {h}, heldout {h2}"
    dec = gate.decide(prop, appr, live, must_skip, now, revoked=revoked_list())
    dec.update({"approval": appr, "must_skip_source": f"eval/dev + eval/heldout candidates.md sha256 {h}"})
    io.write(f"out/{a.run}/gate_decision{tag}.json", json.dumps(dec, indent=1, ensure_ascii=False))
    print(f"APPROVAL recorded: approver '{a.approver}' at {now}, expires {appr['expires_at']}")
    print(f"GATE DECISION: {dec['decision']}")
    for k, v in dec["reasons"].items():
        for r in v: print(f"  {k}: {r}")
    if dec["pending"]: print(f"  pending (attention budget 5): {dec['pending']}")
    return 0


if __name__ == "__main__": sys.exit(main())
