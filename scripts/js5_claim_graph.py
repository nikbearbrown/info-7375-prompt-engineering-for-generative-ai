"""JS5 Step 3: build the claim-to-evidence graph for REPORT.md. Every [C<n>] claim is recomputed from its record; claims without a
registry entry, and factual sentences without a marker, are unsupported. Writes out/claims/graph_<label>.json and prints a summary.

    /usr/bin/python3 -B scripts/js5_claim_graph.py --label v1
"""
import argparse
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


def J(p):
    return json.loads(Path(p).read_text())


def L(p):
    return [json.loads(l) for l in Path(p).read_text().splitlines() if l.strip()]


def c1():
    m = J(ROOT / "snapshot" / "2026-12-10" / "manifest.json")
    n = sum(b["postings"] or 0 for b in m["boards"] if b["outcome"] == "observed")
    boards = sum(1 for b in m["boards"] if b["outcome"] == "observed")
    return {"postings": n, "boards_with_postings": boards}, (n, boards) == (2480, 7)


def c2():
    s = J(RUN / "skip_rate.json")
    return s, s["pool"] == 121 and round(s["skip_rate"] * 100) == 93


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
    real404 = any(l.get("status") == 404 for l in looks)
    return {"answer": g["answer"], "released": g["released"], "real_404": real404}, \
        g["answer"] == "refuse" and g["released"] == [] and real404


def c10():
    gs = L(SEED / "stale" / "gate_log.jsonl")
    rel = [g for g in gs if g["answer"] == "release"]
    appr = [a for a in L(SEED / "stale" / "approvals.jsonl") if a["fingerprint"] == (rel[0]["fingerprint"] if rel else None)]
    return {"released": len(rel[0]["released"]) if rel else 0, "approved_by": [a["approver"] for a in appr]}, \
        bool(rel) and len(rel[0]["released"]) == 5 and [a["approver"] for a in appr] == ["Ethan Gomes"]


def c11():
    r = L(RUN0 / "spotify_recheck.jsonl")
    return [x["status"] for x in r], [x["status"] for x in r] == [200, 404, 404] and r[0]["content"] == 0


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
    "C15": {"record": "out/2026-12-10-v1.1/old_approval_check/ and out/2026-12-10-v1.5/old_approval_check/ gate logs", "check": c15},
    "C8": {"record": "out/seeded/fingerprint/gate_log.jsonl", "check": c8},
    "C9": {"record": "out/seeded/stale/gate_log.jsonl + lookups_release.jsonl", "check": c9},
    "C10": {"record": "out/seeded/stale/gate_log.jsonl + approvals.jsonl", "check": c10},
    "C11": {"record": "out/2026-12-10/spotify_recheck.jsonl", "check": c11},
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
