"""JS5 Step 3: build the claim-to-evidence graph for REPORT.md. Every [C<n>] claim is recomputed from its record; claims without a
registry entry, and factual sentences without a marker, are unsupported. Writes out/claims/graph_<label>.json and prints a summary.

    /usr/bin/python3 -B scripts/js5_claim_graph.py --label v1
"""
import argparse
from datetime import datetime
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from jsagent import claimgraph as cg  # noqa: E402

RUN0 = ROOT / "out" / "2026-12-10"            # the first run, under the v1.0 gate rules (history)
RUN1 = ROOT / "out" / "2026-12-10-v1.1"       # the second run, under the v1.1 gate rules (history)
RUN = ROOT / "out" / "2026-12-10-v1.5"        # the final run: FILTER v1.5, gate rules v1.1
SEED = ROOT / "out" / "seeded"
RUN12 = ROOT / "out" / "2026-12-12"           # the second controlled failure's real proposal, approval and recovery (FAILURE.md section 4-5)


def J(p):
    return json.loads(Path(p).read_text())


def L(p):
    return [json.loads(l) for l in Path(p).read_text().splitlines() if l.strip()]


def c1():
    m = J(ROOT / "snapshot" / "2026-12-10" / "manifest.json")
    n = sum(b["postings"] or 0 for b in m["boards"] if b["outcome"] == "observed")
    out = {b["board"]: b["outcome"] for b in m["boards"]}
    boards = sum(1 for o in out.values() if o == "observed")
    ok = (len(out), boards, n) == (10, 7, 2480) and out["spotify"] == "0 postings, needs review" and \
        out["kraken"] == out["samsara-does-not-exist"] == "not observed"
    return {"configured": len(out), "with_postings": boards, "postings": n, "spotify": out["spotify"], "kraken": out["kraken"],
            "deliberate_404": out["samsara-does-not-exist"]}, ok


def c2():
    s = J(RUN / "skip_rate.json")
    by = s["by_stage"]
    only_filter = by["filter"] == 113 and by["dead"] == by["authorization"] == by["escalated"] == by["deferred"] == 0
    return s, s["pool"] == 121 and round(s["skip_rate"] * 100) == 93 and only_filter


def c3():
    rel = [g for g in L(RUN / "gate_log.jsonl") if g["answer"] == "release"]
    looks = L(RUN / "lookups_release.jsonl")
    first = rel[0]
    ok = len(first["released"]) == 8 and all(l["status"] == 200 for l in looks if l["key"] in first["released"])
    return {"released_at": first["at"], "released": len(first["released"]), "releases": len(rel),
            "statuses": sorted({l["status"] for l in looks if l["key"] in first["released"]})}, ok


def c4():
    a = L(RUN / "approvals.jsonl")
    ok = len(a) == 1 and a[0]["decision"] == "approve" and a[0]["approver"] == "Ethan Gomes" and a[0]["interactive"]
    return {k: a[0][k] for k in ("decision", "approver", "at", "interactive")}, ok


def c5():
    p = J(RUN / "proposal.json")
    sam = {i["title"]: i["authorization"]["sponsorship"] for i in p["shortlist"] if ":samsara:" in i["key"]}
    rel = [g for g in L(RUN / "gate_log.jsonl") if g["answer"] == "release"][0]["released"]
    ok = len(sam) == 2 and set(sam.values()) == {"unclear"} and not p["escalated"] and all(
        i["key"] in rel for i in p["shortlist"] if ":samsara:" in i["key"])
    return {"samsara_sponsorship": sam, "escalated": len(p["escalated"])}, ok


def c14():
    g = [x for x in L(RUN0 / "gate_log.jsonl") if x["answer"] == "release"][0]
    held = sorted(k for k, v in g["per_posting"].items() if v == "escalate")
    return {"released": len(g["released"]), "held_back": held}, len(g["released"]) == 6 and len(held) == 2 and all(":samsara:" in k for k in held)


def c15():
    gs = [L(r / "old_approval_check" / "gate_log.jsonl")[-1] for r in (RUN1, RUN)]
    return [g["answer"] for g in gs], all(g["answer"] == "refuse" and g["released"] == [] for g in gs)


def c6():
    ev = J(RUN / "evaluation.json")
    total = sum(c["total"] for c in ev["by_category"].values())
    skipped = sum(c["skipped"] for c in ev["by_category"].values())
    right = sum(r["for_the_expected_reason"] for r in ev["results"])
    return {"total": total, "skipped": skipped, "for_the_expected_reason": right}, (total, skipped, right) == (17, 17, 8)


def c7():
    r = J(SEED / "fool_2026-12-10-v1.5" / "result.json")["results"]
    attacks = [x for x in r if x["expect"] == "skip"]
    fooled = [x["id"] for x in attacks if x["fooled"]]
    return {"expected_skip": len(attacks), "fooled": fooled}, (len(attacks), fooled) == (6, ["s1", "s8"])


def c8():
    g = L(SEED / "fingerprint" / "gate_log.jsonl")[-1]
    return {"answer": g["answer"], "reasons": g["reasons"]}, g["answer"] == "refuse" and "different proposal" in g["reasons"][0]


def c9():
    g = L(SEED / "stale" / "gate_log.jsonl")[0]
    looks = L(SEED / "stale" / "lookups_release.jsonl")
    (key, closed), = g["seeded_closed"].items()
    sub = [l for l in looks if l.get("key") == key and "SEEDED" in l]
    hit = [l for l in looks if l.get("key") == closed and l.get("status") == 404]
    ok = g["answer"] == "refuse" and g["released"] == [] and bool(sub) and bool(hit) and key in " ".join(g["reasons"])
    return {"answer": g["answer"], "released": g["released"], "shortlisted": key, "looked_up_at": closed,
            "status_of_closed": hit[0]["status"] if hit else None}, ok


def c16():
    p, a = J(RUN / "proposal.json"), L(RUN / "approvals.jsonl")[0]
    secs = (datetime.fromisoformat(a["at"]) - datetime.fromisoformat(p["created_at"])).total_seconds()
    return {"proposal_built": p["created_at"], "approved": a["at"], "seconds": secs, "postings": len(p["review"])}, \
        round(secs) == 89 and len(p["review"]) == 8


def c18():
    pairs = {"v1.0": (RUN0 / "proposal.json", RUN0 / "approvals.jsonl"),
             "recovery (SEEDED)": (SEED / "stale" / "recovery_proposal.json", SEED / "stale" / "approvals.jsonl"),
             "v1.1": (RUN1 / "proposal.json", RUN1 / "approvals.jsonl"),
             "v1.5": (RUN / "proposal.json", RUN / "approvals.jsonl")}
    secs = {}
    for name, (prop, appr) in pairs.items():
        p = J(prop)
        fp = __import__("jsagent.gate", fromlist=["gate"]).fingerprint(p)
        a = [x for x in L(appr) if x.get("decision") == "approve" and x.get("fingerprint") == fp][-1]
        secs[name] = round((datetime.fromisoformat(a["at"]) - datetime.fromisoformat(p["created_at"])).total_seconds())
    ok = round(secs["v1.0"] / 60) == 6 and secs["recovery (SEEDED)"] == 86 and secs["v1.1"] == 88 and secs["v1.5"] == 89
    return secs, ok


def c17():
    out = subprocess.run(["git", "show", "--stat", "--format=%s", "565d6e4"], cwd=ROOT, capture_output=True, text=True).stdout
    both = "eval/seeded_fool.json" in out and "jsagent/gate.py" in out
    return {"commit": "565d6e4", "changes_rule_and_attempts": both}, both


def c10():
    gs = L(SEED / "stale" / "gate_log.jsonl")
    rel = [g for g in gs if g["answer"] == "release"]
    appr = [a for a in L(SEED / "stale" / "approvals.jsonl") if a["fingerprint"] == (rel[0]["fingerprint"] if rel else None)]
    return {"released": len(rel[0]["released"]) if rel else 0, "approved_by": [a["approver"] for a in appr]}, \
        bool(rel) and len(rel[0]["released"]) == 5 and [a["approver"] for a in appr] == ["Ethan Gomes"]


def c11():
    r = L(RUN0 / "spotify_recheck.jsonl")
    return [x["status"] for x in r], [x["status"] for x in r] == [200, 404, 404] and r[0]["content"] == 0


def c19():
    g = L(SEED / "timeout" / "gate_log.jsonl")[0]
    (key, t), = g["seeded_timeout"].items()
    rec = [l for l in L(SEED / "timeout" / "lookups_release.jsonl") if l.get("key") == key and "attempts" in l][0]
    others = [v for k, v in g["per_posting"].items() if k != key]
    ok = (g["answer"] == "defer" and g["released"] == [] and t == 0.001 and len(rec["attempts"]) == 3
          and rec["outcome"] == "cannot tell" and others == ["live"] * 7)
    return {"answer": g["answer"], "released": g["released"], "seeded_timeout": g["seeded_timeout"],
            "attempts": len(rec["attempts"]), "others_live": others.count("live")}, ok


def c20():
    defer = L(SEED / "timeout" / "gate_log.jsonl")[0]
    rel = [g for g in L(RUN12 / "gate_log.jsonl") if g["answer"] == "release"][0]
    appr = L(RUN12 / "approvals.jsonl")
    fp = __import__("jsagent.gate", fromlist=["gate"]).fingerprint(J(RUN12 / "proposal.json"))
    mins = (datetime.fromisoformat(rel["at"]) - datetime.fromisoformat(defer["at"])).total_seconds() / 60
    ok = (round(mins) == 9 and len(rel["released"]) == 8 and rel["fingerprint"] == defer["fingerprint"] == fp
          and len(appr) == 1 and appr[0]["fingerprint"] == fp and "seeded_timeout" not in rel)
    return {"minutes_after_defer": round(mins, 1), "released": len(rel["released"]), "same_fingerprint": rel["fingerprint"] == fp,
            "approvals": len(appr)}, ok


def c21():
    def labels(folder):
        g = L(SEED / folder / "gate_log.jsonl")[0]
        (key, _), = g["seeded_timeout"].items()
        rec = [l for l in L(SEED / folder / "lookups_release.jsonl") if l.get("key") == key and "attempts" in l][0]
        return [a["outcome"] for a in rec["attempts"]]
    before, after = labels("timeout"), labels("timeout_after_fix")
    test_first = subprocess.run(["git", "merge-base", "--is-ancestor", "e8d739b", "9d1ecdb"], cwd=ROOT).returncode == 0
    ok = before == ["connection"] * 3 and after == ["timeout"] * 3 and test_first
    return {"before_fix": before, "after_fix": after, "test_commit_before_fix": test_first}, ok


def c12():
    out = subprocess.run([sys.executable, "-B", "-m", "unittest", "discover", "-s", "tests"], cwd=ROOT, capture_output=True, text=True)
    line = next((l for l in out.stderr.splitlines() if l.startswith("Ran ")), "")
    return {"ran": line, "ok": out.stderr.strip().endswith("OK")}, out.stderr.strip().endswith("OK")


REGISTRY = {
    "C1": {"record": "snapshot/2026-12-10/manifest.json", "check": c1},
    "C2": {"record": "out/2026-12-10-v1.5/skip_rate.json", "check": c2},
    "C3": {"record": "out/2026-12-10-v1.5/gate_log.jsonl + lookups_release.jsonl", "check": c3},
    "C4": {"record": "out/2026-12-10-v1.5/approvals.jsonl", "check": c4},
    "C5": {"record": "out/2026-12-10-v1.5/proposal.json + gate_log.jsonl", "check": c5},
    "C6": {"record": "out/2026-12-10-v1.5/evaluation.json", "check": c6},
    "C7": {"record": "out/seeded/fool_2026-12-10-v1.5/result.json", "check": c7},
    "C14": {"record": "out/2026-12-10/gate_log.jsonl (the first run, v1.0 rules)", "check": c14},
    "C16": {"record": "out/2026-12-10-v1.5/proposal.json (created_at) + approvals.jsonl (at)", "check": c16},
    "C17": {"record": "git commit 565d6e4", "check": c17},
    "C18": {"record": "the four proposal.json (created_at) and approvals.jsonl (at) pairs", "check": c18},
    "C15": {"record": "out/2026-12-10-v1.1/old_approval_check/ and out/2026-12-10-v1.5/old_approval_check/ gate logs", "check": c15},
    "C8": {"record": "out/seeded/fingerprint/gate_log.jsonl", "check": c8},
    "C9": {"record": "out/seeded/stale/gate_log.jsonl + lookups_release.jsonl", "check": c9},
    "C10": {"record": "out/seeded/stale/gate_log.jsonl + approvals.jsonl", "check": c10},
    "C11": {"record": "out/2026-12-10/spotify_recheck.jsonl", "check": c11},
    "C19": {"record": "out/seeded/timeout/gate_log.jsonl + lookups_release.jsonl", "check": c19},
    "C20": {"record": "out/2026-12-12/gate_log.jsonl + approvals.jsonl, out/seeded/timeout/gate_log.jsonl", "check": c20},
    "C21": {"record": "out/seeded/timeout/ and out/seeded/timeout_after_fix/ lookups; git commits e8d739b, 9d1ecdb", "check": c21},
    "C12": {"record": "the test suite, run now", "check": c12},
}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--label", required=True)
    a = ap.parse_args()
    g = cg.graph((ROOT / "REPORT.md").read_text(), REGISTRY)
    out = ROOT / "out" / "claims" / f"graph_{a.label}.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    if out.exists():
        sys.exit(f"refused: {out} exists")
    out.write_text(json.dumps(g, indent=1, default=str) + "\n")
    for n in g["claims"]:
        print(f"  {n['id']:4} {n['status']:13} {n['text'][:80]}")
    for u in g["unmarked"]:
        print(f"  ---- unmarked      {u[:80]}")
    print("clean" if g["clean"] else "NOT clean")


if __name__ == "__main__":
    main()
